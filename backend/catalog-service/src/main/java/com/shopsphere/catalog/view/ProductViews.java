package com.shopsphere.catalog.view;

import java.util.UUID;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

import com.shopsphere.catalog.view.ProductCache.CategoryRefreshed;
import com.shopsphere.catalog.view.ProductCache.ProductRefreshed;

/** Keeps the read model up to date (projection). Every method belongs to the transaction of the change. */
@Component
public class ProductViews {

    private final JdbcClient jdbc;
    private final ApplicationEventPublisher events;

    ProductViews(JdbcClient jdbc, ApplicationEventPublisher events) {
        this.jdbc = jdbc;
        this.events = events;
    }

    /** Builds the row of a product again. The stock is not touched: inventory-service decides about it. */
    public void refreshProduct(UUID productId) {
        refresh("p.id", productId);
        events.publishEvent(new ProductRefreshed(productId));
    }

    /** Every row contains the name of its category. */
    public void refreshCategory(UUID categoryId) {
        refresh("c.id", categoryId);
        events.publishEvent(new CategoryRefreshed());
    }

    private void refresh(String column, UUID id) {
        jdbc.sql("""
                insert into product_views (id, sku, name, description, price, category_id, category_name,
                                           category_description, active)
                select p.id, p.sku, p.name, p.description, p.price, c.id, c.name, c.description, p.active
                from products p join categories c on c.id = p.category_id
                where %s = :id
                on conflict (id) do update set
                    sku = excluded.sku, name = excluded.name, description = excluded.description,
                    price = excluded.price, category_id = excluded.category_id,
                    category_name = excluded.category_name, category_description = excluded.category_description,
                    active = excluded.active
                """.formatted(column)).param("id", id).update();
    }

    /** Events can overtake each other, so an older version must not replace a newer one. */
    public void updateAvailability(AvailabilityChanged event) {
        jdbc.sql("""
                update product_views set in_stock = :inStock, availability_version = :version
                where id = :productId and availability_version < :version
                """)
                .param("productId", event.productId())
                .param("inStock", event.inStock())
                .param("version", event.version())
                .update();
        events.publishEvent(new ProductRefreshed(event.productId()));
    }
}
