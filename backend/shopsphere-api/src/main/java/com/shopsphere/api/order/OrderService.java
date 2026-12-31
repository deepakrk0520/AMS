package com.shopsphere.api.order;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.customer.CustomerService;
import com.shopsphere.api.customer.PostalAddress;
import com.shopsphere.api.exception.ConflictException;
import com.shopsphere.api.exception.ResourceNotFoundException;
import com.shopsphere.api.inventory.InventoryService;
import com.shopsphere.api.payment.PaymentResponse;
import com.shopsphere.api.payment.PaymentService;

/** Order history and lifecycle. New orders are created by CheckoutService. */
@Service
@Transactional
public class OrderService {

    private static final Logger log = LoggerFactory.getLogger(OrderService.class);

    private final OrderRepository orders;
    private final CustomerService customerService;
    private final InventoryService inventoryService;
    private final PaymentService paymentService;
    private final ApplicationEventPublisher events;

    public OrderService(OrderRepository orders, CustomerService customerService, InventoryService inventoryService,
            PaymentService paymentService, ApplicationEventPublisher events) {
        this.orders = orders;
        this.customerService = customerService;
        this.inventoryService = inventoryService;
        this.paymentService = paymentService;
        this.events = events;
    }

    /** Saves immediately, so a reused idempotency key is refused before any payment is taken. */
    public Order place(UUID customerId, String idempotencyKey, PostalAddress shippingAddress,
            List<OrderItem> items) {
        return orders.saveAndFlush(new Order(customerId, idempotencyKey, shippingAddress, items));
    }

    @Transactional(readOnly = true)
    public Optional<OrderResponse> findPlaced(UUID customerId, String idempotencyKey) {
        return orders.findByCustomerIdAndIdempotencyKey(customerId, idempotencyKey).map(OrderResponse::from);
    }

    @Transactional(readOnly = true)
    public Page<OrderResponse> listOwn(String email, Pageable pageable) {
        return orders.findByCustomerId(customerService.idOf(email), pageable).map(OrderResponse::from);
    }

    @Transactional(readOnly = true)
    public OrderResponse getOwn(String email, UUID id) {
        return OrderResponse.from(findOwn(email, id));
    }

    @Transactional(readOnly = true)
    public PaymentResponse paymentOfOwn(String email, UUID id) {
        return paymentService.forOrder(findOwn(email, id).getId());
    }

    public OrderResponse cancelOwn(String email, UUID id) {
        return changeStatus(findOwn(email, id), OrderStatus.CANCELLED);
    }

    @Transactional(readOnly = true)
    public Page<OrderResponse> search(OrderStatus status, Pageable pageable) {
        return orders.search(status, pageable).map(OrderResponse::from);
    }

    @Transactional(readOnly = true)
    public OrderResponse get(UUID id) {
        return OrderResponse.from(find(id));
    }

    public OrderResponse updateStatus(UUID id, OrderStatus status) {
        if (OrderStatus.SET_BY_CHECKOUT.contains(status)) {
            throw new ConflictException("Only the checkout can set the status " + status);
        }
        return changeStatus(find(id), status);
    }

    /** Cancelling also puts the items back in stock. The event leads to the refund. */
    private OrderResponse changeStatus(Order order, OrderStatus next) {
        order.changeStatus(next);
        if (next == OrderStatus.CANCELLED) {
            order.getItems().forEach(item -> inventoryService.changeStock(item.productId(), item.quantity()));
            paymentService.requestRefund(order.getId());
            events.publishEvent(new OrderCancelled(order.getId()));
        }
        log.info("Order status changed: orderId={}, status={}", order.getId(), next);
        return OrderResponse.from(order);
    }

    private Order findOwn(String email, UUID id) {
        return orders.findByIdAndCustomerId(id, customerService.idOf(email))
                .orElseThrow(() -> new ResourceNotFoundException("Order", id));
    }

    public Order find(UUID id) {
        return orders.findById(id).orElseThrow(() -> new ResourceNotFoundException("Order", id));
    }
}
