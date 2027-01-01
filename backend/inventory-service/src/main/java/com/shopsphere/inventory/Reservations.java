package com.shopsphere.inventory;

import java.util.Comparator;
import java.util.List;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.inventory.ReservationRequest.Item;

/**
 * The part of inventory-service in the checkout saga: take the stock for an order, and give it back (compensation).
 * Both can be repeated. They can even arrive in the wrong order, when a checkout is given up while its request is
 * still on the way. Then the order is already marked as released, and nothing is taken for it any more.
 */
@Service
@Transactional
class Reservations {

    private static final Logger log = LoggerFactory.getLogger(Reservations.class);
    /** Always in this order, so that two orders cannot block each other (deadlock). */
    private static final Comparator<Item> BY_PRODUCT = Comparator.comparing(Item::productId);

    private final JdbcClient jdbc;
    private final Stock stock;

    Reservations(JdbcClient jdbc, Stock stock) {
        this.jdbc = jdbc;
        this.stock = stock;
    }

    /** All items or none. */
    void reserve(UUID orderId, List<Item> items) {
        boolean isNew = jdbc.sql("""
                insert into reservations (order_id, status, created_at) values (:orderId, 'RESERVED', now())
                on conflict do nothing
                """).param("orderId", orderId).update() == 1;
        if (!isNew) {
            refuseIfReleased(orderId);
            return;
        }
        items.stream().sorted(BY_PRODUCT).forEach(item -> {
            stock.change(item.productId(), -item.quantity());
            jdbc.sql("insert into reservation_items (order_id, product_id, quantity) values (?, ?, ?)")
                    .params(orderId, item.productId(), item.quantity()).update();
        });
        log.info("Stock reserved: orderId={}, items={}", orderId, items.size());
    }

    private void refuseIfReleased(UUID orderId) {
        String status = jdbc.sql("select status from reservations where order_id = :orderId")
                .param("orderId", orderId).query(String.class).single();
        if (status.equals("RELEASED")) {
            throw new ConflictException("The order %s was given up".formatted(orderId));
        }
    }

    void release(UUID orderId) {
        jdbc.sql("""
                insert into reservations (order_id, status, created_at) values (:orderId, 'RELEASED', now())
                on conflict (order_id) do update set status = 'RELEASED'
                """).param("orderId", orderId).update();
        List<Item> items = jdbc.sql("""
                delete from reservation_items where order_id = :orderId returning product_id, quantity
                """).param("orderId", orderId).query(Item.class).list();
        items.stream().sorted(BY_PRODUCT).forEach(item -> stock.change(item.productId(), item.quantity()));
        log.info("Stock released: orderId={}, items={}", orderId, items.size());
    }
}
