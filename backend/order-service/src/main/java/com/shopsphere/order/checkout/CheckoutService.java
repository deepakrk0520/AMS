package com.shopsphere.order.checkout;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

import io.micrometer.observation.annotation.Observed;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.order.client.CartClient;
import com.shopsphere.order.client.CatalogClient;
import com.shopsphere.order.client.CatalogClient.Product;
import com.shopsphere.order.client.CustomerClient;
import com.shopsphere.order.client.InventoryClient;
import com.shopsphere.order.client.InventoryClient.Reservation;
import com.shopsphere.order.client.PaymentClient;
import com.shopsphere.order.client.PaymentClient.Charge;
import com.shopsphere.order.order.Order;
import com.shopsphere.order.order.OrderItem;
import com.shopsphere.order.order.OrderPlaced.Item;
import com.shopsphere.order.order.OrderResponse;
import com.shopsphere.order.order.OrderService;

/**
 * Turns a cart into a paid order. The steps belong to several services with their own databases, so no transaction
 * can cover them. Instead this class leads a saga (orchestration):
 *
 * <ol>
 * <li>Read the cart, the prices and the address.
 * <li>inventory-service: take the stock.
 * <li>Save the order, which is still waiting for its payment.
 * <li>payment-service: take the money. From here on there is no way back.
 * <li>cart-service: remove the items. Save the order as paid.
 * </ol>
 *
 * If a step before the payment fails, or the payment itself, {@link CheckoutSteps#undo} ends the saga and the event
 * {@link CheckoutFailed} undoes the other steps. If this service stops in the middle, {@link CheckoutRecovery}
 * finishes the work. Every call can be repeated, because all of them carry the id of the order.
 */
@Service
public class CheckoutService {

    private static final Logger log = LoggerFactory.getLogger(CheckoutService.class);

    private final CheckoutSteps steps;
    private final OrderService orderService;
    private final CartClient carts;
    private final CatalogClient catalog;
    private final CustomerClient customers;
    private final InventoryClient inventory;
    private final PaymentClient payments;

    CheckoutService(CheckoutSteps steps, OrderService orderService, CartClient carts, CatalogClient catalog,
            CustomerClient customers, InventoryClient inventory, PaymentClient payments) {
        this.steps = steps;
        this.orderService = orderService;
        this.carts = carts;
        this.catalog = catalog;
        this.customers = customers;
        this.inventory = inventory;
        this.payments = payments;
    }

    @Observed(name = "shopsphere.checkout")
    public OrderResponse checkout(UUID customerId, String idempotencyKey, CheckoutRequest request) {
        return orderService.findPlaced(customerId, idempotencyKey)
                .orElseGet(() -> placeOrder(customerId, idempotencyKey, request));
    }

    private OrderResponse placeOrder(UUID customerId, String idempotencyKey, CheckoutRequest request) {
        UUID orderId = steps.begin(customerId);
        List<Item> items;
        try {
            items = carts.items(customerId);
            Order order = new Order(orderId, customerId, idempotencyKey,
                    customers.address(customerId, request.addressId()), withCurrentPrices(items));
            inventory.reserve(orderId, new Reservation(items));
            steps.place(order);
            payments.charge(orderId, new Charge(customerId, order.getTotal(), request.paymentToken()));
        } catch (RuntimeException ex) {
            steps.undo(orderId);
            throw ex;
        }
        emptyCart(customerId, orderId, items);
        return steps.complete(orderId);
    }

    private List<OrderItem> withCurrentPrices(List<Item> items) {
        if (items.isEmpty()) {
            throw new ConflictException("Cart is empty");
        }
        Map<UUID, Product> products = catalog.products(items.stream().map(Item::productId).toList()).stream()
                .collect(Collectors.toMap(Product::id, Function.identity()));
        return items.stream().map(item -> toOrderItem(products.get(item.productId()), item.quantity())).toList();
    }

    private static OrderItem toOrderItem(Product product, int quantity) {
        if (!product.active()) {
            throw new ConflictException("%s is no longer available".formatted(product.name()));
        }
        return new OrderItem(product.id(), product.sku(), product.name(), product.price(), quantity);
    }

    /** So that the cart is empty at once. If it does not work, the event OrderPlaced does the same a little later. */
    private void emptyCart(UUID customerId, UUID orderId, List<Item> items) {
        try {
            carts.removePurchased(customerId, orderId, items);
        } catch (ServiceUnavailableException ex) {
            log.warn("The cart will be emptied later: orderId={}", orderId);
        }
    }
}
