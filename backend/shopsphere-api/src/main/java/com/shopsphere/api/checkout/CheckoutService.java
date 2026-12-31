package com.shopsphere.api.checkout;

import java.util.List;
import java.util.UUID;

import io.micrometer.observation.annotation.Observed;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.cart.CartItem;
import com.shopsphere.api.cart.CartService;
import com.shopsphere.api.customer.CustomerService;
import com.shopsphere.api.customer.PostalAddress;
import com.shopsphere.api.exception.ConflictException;
import com.shopsphere.api.inventory.InventoryService;
import com.shopsphere.api.order.Order;
import com.shopsphere.api.order.OrderItem;
import com.shopsphere.api.order.OrderPlaced;
import com.shopsphere.api.order.OrderResponse;
import com.shopsphere.api.order.OrderService;
import com.shopsphere.api.payment.PaymentService;
import com.shopsphere.api.product.Product;

/**
 * Turns a cart into a paid order in one transaction. If any step fails, including the payment,
 * everything rolls back: no order, stock unchanged, cart kept.
 */
@Service
@Transactional
public class CheckoutService {

    private static final Logger log = LoggerFactory.getLogger(CheckoutService.class);

    private final CustomerService customerService;
    private final CartService cartService;
    private final OrderService orderService;
    private final InventoryService inventoryService;
    private final PaymentService paymentService;
    private final ApplicationEventPublisher events;

    public CheckoutService(CustomerService customerService, CartService cartService, OrderService orderService,
            InventoryService inventoryService, PaymentService paymentService, ApplicationEventPublisher events) {
        this.customerService = customerService;
        this.cartService = cartService;
        this.orderService = orderService;
        this.inventoryService = inventoryService;
        this.paymentService = paymentService;
        this.events = events;
    }

    @Observed(name = "shopsphere.checkout")
    public OrderResponse checkout(String email, String idempotencyKey, CheckoutRequest request) {
        UUID customerId = customerService.idOf(email);
        Order order = orderService.findPlaced(customerId, idempotencyKey)
                .orElseGet(() -> placeOrder(customerId, idempotencyKey, request));
        return OrderResponse.from(order);
    }

    private Order placeOrder(UUID customerId, String idempotencyKey, CheckoutRequest request) {
        List<OrderItem> items = cartService.lockItems(customerId).stream().map(CheckoutService::toOrderItem).toList();
        if (items.isEmpty()) {
            throw new ConflictException("Cart is empty");
        }
        PostalAddress address = customerService.findAddress(customerId, request.addressId()).getPostalAddress();

        Order order = orderService.place(customerId, idempotencyKey, address, items);
        items.forEach(item -> inventoryService.changeStock(item.productId(), -item.quantity()));
        cartService.clear(customerId);
        paymentService.charge(order.getId(), order.getTotal(), request.paymentToken());
        events.publishEvent(new OrderPlaced(order.getId(), order.getTotal()));

        log.info("Order placed: orderId={}, items={}, total={}", order.getId(), items.size(), order.getTotal());
        return order;
    }

    private static OrderItem toOrderItem(CartItem item) {
        Product product = item.getProduct();
        if (!product.isActive()) {
            throw new ConflictException("%s is no longer available".formatted(product.getName()));
        }
        return new OrderItem(product.getId(), product.getSku(), product.getName(), product.getPrice(),
                item.getQuantity());
    }
}
