package com.shopsphere.order.order;

import java.util.Optional;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.common.error.ResourceNotFoundException;

/** Order history and lifecycle. New orders are created by CheckoutService. */
@Service
@Transactional
public class OrderService {

    private static final Logger log = LoggerFactory.getLogger(OrderService.class);

    private final OrderRepository orders;
    private final ApplicationEventPublisher events;

    public OrderService(OrderRepository orders, ApplicationEventPublisher events) {
        this.orders = orders;
        this.events = events;
    }

    /** The result of an earlier checkout with the same key, if it has ended. */
    @Transactional(readOnly = true)
    public Optional<OrderResponse> findPlaced(UUID customerId, String idempotencyKey) {
        return orders.findByCustomerIdAndIdempotencyKeyAndStatusNot(customerId, idempotencyKey, OrderStatus.PENDING)
                .map(OrderResponse::from);
    }

    @Transactional(readOnly = true)
    public Page<OrderResponse> listOwn(UUID customerId, Pageable pageable) {
        return orders.findByCustomerId(customerId, pageable).map(OrderResponse::from);
    }

    @Transactional(readOnly = true)
    public OrderResponse getOwn(UUID customerId, UUID id) {
        return OrderResponse.from(findOwn(customerId, id));
    }

    public OrderResponse cancelOwn(UUID customerId, UUID id) {
        return changeStatus(findOwn(customerId, id), OrderStatus.CANCELLED);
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

    /** The event about a cancelled order puts the items back in stock and leads to the refund. */
    private OrderResponse changeStatus(Order order, OrderStatus next) {
        order.changeStatus(next);
        if (next == OrderStatus.CANCELLED) {
            events.publishEvent(new OrderCancelled(order.getId()));
        }
        log.info("Order status changed: orderId={}, status={}", order.getId(), next);
        return OrderResponse.from(order);
    }

    private Order findOwn(UUID customerId, UUID id) {
        return orders.findByIdAndCustomerId(id, customerId)
                .orElseThrow(() -> new ResourceNotFoundException("Order", id));
    }

    private Order find(UUID id) {
        return orders.findById(id).orElseThrow(() -> new ResourceNotFoundException("Order", id));
    }
}
