package com.shopsphere.order.checkout;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.order.order.Order;
import com.shopsphere.order.order.OrderPlaced;
import com.shopsphere.order.order.OrderRepository;
import com.shopsphere.order.order.OrderResponse;
import com.shopsphere.order.order.OrderStatus;

/**
 * The steps of the checkout in our own database. Each method is one transaction: all of it happens, or nothing.
 * The table {@code checkouts} is the memory of the saga: a row exists as long as a checkout is running. Whoever
 * deletes the row decides how the checkout ends, so it can only end once.
 */
@Service
@Transactional
class CheckoutSteps {

    private static final Logger log = LoggerFactory.getLogger(CheckoutSteps.class);

    private final JdbcClient jdbc;
    private final OrderRepository orders;
    private final ApplicationEventPublisher events;

    CheckoutSteps(JdbcClient jdbc, OrderRepository orders, ApplicationEventPublisher events) {
        this.jdbc = jdbc;
        this.orders = orders;
        this.events = events;
    }

    /** Returns the id of the new order. A customer can have only one running checkout, so nothing is bought twice. */
    UUID begin(UUID customerId) {
        UUID orderId = UUID.randomUUID();
        boolean isFree = jdbc.sql("""
                insert into checkouts (order_id, customer_id, created_at) values (:orderId, :customerId, now())
                on conflict do nothing
                """).param("orderId", orderId).param("customerId", customerId).update() == 1;
        if (!isFree) {
            throw new ConflictException("Another checkout is still running");
        }
        return orderId;
    }

    void place(Order order) {
        orders.saveAndFlush(order);
    }

    OrderResponse complete(UUID orderId) {
        if (!end(orderId)) {
            throw new ConflictException("The checkout has already ended");
        }
        Order order = orders.findById(orderId).orElseThrow();
        order.changeStatus(OrderStatus.PAID);
        events.publishEvent(OrderPlaced.from(order));
        log.info("Order placed: orderId={}, items={}, total={}", orderId, order.getItems().size(), order.getTotal());
        return OrderResponse.from(order);
    }

    /** The other services undo their part when they receive the event. There may be no order yet. */
    void undo(UUID orderId) {
        if (end(orderId)) {
            orders.findById(orderId).ifPresent(Order::failPayment);
            events.publishEvent(new CheckoutFailed(orderId));
            log.info("Checkout undone: orderId={}", orderId);
        }
    }

    private boolean end(UUID orderId) {
        return jdbc.sql("delete from checkouts where order_id = :orderId").param("orderId", orderId).update() == 1;
    }

    @Transactional(readOnly = true)
    List<UUID> findStartedBefore(Instant time) {
        return jdbc.sql("select order_id from checkouts where created_at < :time")
                .param("time", Timestamp.from(time)).query(UUID.class).list();
    }
}
