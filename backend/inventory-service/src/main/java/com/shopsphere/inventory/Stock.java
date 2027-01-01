package com.shopsphere.inventory;

import java.util.Map;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.common.error.ResourceNotFoundException;

/** The only place that changes quantities. */
@Component
class Stock {

    private static final Logger log = LoggerFactory.getLogger(Stock.class);

    private final JdbcClient jdbc;
    private final ApplicationEventPublisher events;

    Stock(JdbcClient jdbc, ApplicationEventPublisher events) {
        this.jdbc = jdbc;
        this.events = events;
    }

    private record Level(int quantity, long version) {
    }

    /**
     * Adds ({@code change > 0}) or takes ({@code change < 0}) stock. One statement checks and changes it, so
     * simultaneous orders cannot oversell.
     */
    void change(UUID productId, int change) {
        Level level = jdbc.sql("""
                update inventory set quantity = quantity + :change, version = version + 1
                where product_id = :productId and quantity + :change >= 0
                returning quantity, version
                """)
                .params(Map.of("productId", productId, "change", change))
                .query(Level.class).optional().orElseThrow(() -> refusal(productId));
        log.info("Stock changed: productId={}, change={}", productId, change);
        boolean wasInStock = level.quantity() - change > 0;
        boolean inStock = level.quantity() > 0;
        if (wasInStock != inStock) {
            events.publishEvent(new AvailabilityChanged(productId, inStock, level.version()));
        }
    }

    private RuntimeException refusal(UUID productId) {
        return jdbc.sql("select 'Only ' || quantity || ' of ' || product_name || ' in stock' "
                + "from inventory where product_id = :productId").param("productId", productId)
                .query(String.class).optional().<RuntimeException>map(ConflictException::new)
                .orElseGet(() -> new ResourceNotFoundException("Product", productId));
    }
}
