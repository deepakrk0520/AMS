package com.shopsphere.inventory;

import java.util.UUID;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import com.shopsphere.common.events.EventHandler;

/** Every new product gets a stock record with the quantity 0. Later changes update its SKU and name. */
@Component
class ProductCopies {

    private final JdbcClient jdbc;

    ProductCopies(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** The part of the event from catalog-service that matters here. */
    record ProductChanged(UUID productId, String sku, String name, long version) {
    }

    /** Events can overtake each other, so an older version must not replace a newer one. */
    void update(ProductChanged product) {
        jdbc.sql("""
                insert into inventory (product_id, sku, product_name, product_version)
                values (:productId, :sku, :name, :version)
                on conflict (product_id) do update set
                    sku = excluded.sku, product_name = excluded.product_name,
                    product_version = excluded.product_version
                where inventory.product_version < excluded.product_version
                """).paramSource(product).update();
    }

    @Configuration
    static class Subscription {

        @Bean
        EventHandler<ProductChanged> productChanged(ProductCopies copies) {
            return new EventHandler<>("product.changed", ProductChanged.class, copies::update);
        }
    }
}
