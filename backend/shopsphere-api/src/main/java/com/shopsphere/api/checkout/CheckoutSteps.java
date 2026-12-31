package com.shopsphere.api.checkout;

import java.util.List;
import java.util.UUID;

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
import com.shopsphere.api.order.OrderPaymentFailed;
import com.shopsphere.api.order.OrderPlaced;
import com.shopsphere.api.order.OrderResponse;
import com.shopsphere.api.order.OrderService;
import com.shopsphere.api.order.OrderStatus;
import com.shopsphere.api.payment.PaymentService;
import com.shopsphere.api.product.Product;

/** The database steps of the checkout. Each method is one transaction: all of it happens, or nothing. */
@Service
@Transactional
class CheckoutSteps {

    private static final Logger log = LoggerFactory.getLogger(CheckoutSteps.class);

    private final CustomerService customerService;
    private final CartService cartService;
    private final OrderService orderService;
    private final InventoryService inventoryService;
    private final PaymentService paymentService;
    private final ApplicationEventPublisher events;

    CheckoutSteps(CustomerService customerService, CartService cartService, OrderService orderService,
            InventoryService inventoryService, PaymentService paymentService, ApplicationEventPublisher events) {
        this.customerService = customerService;
        this.cartService = cartService;
        this.orderService = orderService;
        this.inventoryService = inventoryService;
        this.paymentService = paymentService;
        this.events = events;
    }

    public Order begin(UUID customerId, String idempotencyKey, UUID addressId) {
        List<OrderItem> items = cartService.lockItems(customerId).stream().map(CheckoutSteps::toOrderItem).toList();
        if (items.isEmpty()) {
            throw new ConflictException("Cart is empty");
        }
        PostalAddress address = customerService.findAddress(customerId, addressId).getPostalAddress();

        Order order = orderService.place(customerId, idempotencyKey, address, items);
        items.forEach(item -> inventoryService.changeStock(item.productId(), -item.quantity()));
        cartService.clear(customerId);
        return order;
    }

    public OrderResponse complete(UUID orderId, String paymentReference) {
        Order order = orderService.find(orderId);
        order.changeStatus(OrderStatus.PAID);
        paymentService.record(orderId, order.getTotal(), paymentReference);
        events.publishEvent(new OrderPlaced(orderId, order.getTotal()));
        log.info("Order placed: orderId={}, items={}, total={}", orderId, order.getItems().size(), order.getTotal());
        return OrderResponse.from(order);
    }

    /** The compensation for {@link #begin}. The event makes sure that no money is kept either. */
    public void undo(UUID orderId) {
        Order order = orderService.find(orderId);
        customerService.lock(order.getCustomerId()); // before the stock, in the same order as in begin()
        order.failPayment();
        order.getItems().forEach(item -> {
            inventoryService.changeStock(item.productId(), item.quantity());
            cartService.putBack(order.getCustomerId(), item.productId(), item.quantity());
        });
        events.publishEvent(new OrderPaymentFailed(orderId));
        log.info("Checkout undone: orderId={}", orderId);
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
