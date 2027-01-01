package com.shopsphere.cart;

import java.math.BigDecimal;
import java.util.UUID;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

/** Updates the copies of the products when catalog-service reports a change. */
@Component
class ProductCopies {

    private final JdbcClient jdbc;

    ProductCopies(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** The event from catalog-service. */
    record ProductChanged(UUID productId, String sku, String name, BigDecimal price, boolean active, long version) {
    }

    /** Events can overtake each other, so an older version must not replace a newer one. */
    void update(ProductChanged product) {
        jdbc.sql("""
                insert into products (id, sku, name, price, active, version)
                values (:productId, :sku, :name, :price, :active, :version)
                on conflict (id) do update set
                    sku = excluded.sku, name = excluded.name, price = excluded.price, active = excluded.active,
                    version = excluded.version
                where products.version < excluded.version
                """).paramSource(product).update();
    }
}
