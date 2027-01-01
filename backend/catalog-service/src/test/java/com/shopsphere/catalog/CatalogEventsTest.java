package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import com.jayway.jsonpath.JsonPath;
import org.junit.jupiter.api.Test;

/** The other side of catalog-service: what it tells others, and what it learns from inventory-service. */
class CatalogEventsTest extends CatalogTest {

    @Test
    void everyChangeOfAProductIsPublishedWithARisingVersion() {
        String categoryId = newCategory();
        String id = newProduct("Lamp", "10.00", categoryId);
        put(ADMIN, "/api/v1/admin/products/" + id, productJson("sku-" + id, "Lamp", "12.50", categoryId));
        patch(ADMIN, "/api/v1/admin/products/" + id + "/status", "{\"active\": false}");

        eventually(() -> {
            List<String> events = sentEvents("product.changed", id);
            assertThat(events).extracting(event -> JsonPath.<Integer>read(event, "$.version")).containsExactly(0, 1, 2);
            assertThat(events).extracting(event -> JsonPath.<Double>read(event, "$.price"))
                    .containsExactly(10.0, 12.5, 12.5);
            assertThat(JsonPath.<Boolean>read(events.getLast(), "$.active")).isFalse();
        });
    }

    @Test
    void aRefusedChangeIsNotPublished() {
        String sku = unique("sku");
        String categoryId = newCategory();
        post(ADMIN, "/api/v1/admin/products", productJson(sku, "Pen", "1", categoryId));
        post(ADMIN, "/api/v1/admin/products", productJson(sku, "Second pen", "1", categoryId));
        eventually(() -> assertThat(sentEvents("product.changed", sku)).hasSize(1));
    }

    @Test
    void theShopShowsWhetherAProductIsInStock() {
        String id = newProduct("Lamp", "10");
        assertThat(inStock(id)).isFalse();

        availabilityChanged(id, true, 1);
        eventually(() -> assertThat(inStock(id)).isTrue());

        // An admin edits the product: the stock must not be forgotten.
        patch(ADMIN, "/api/v1/admin/products/" + id + "/status", "{\"active\": true}");
        assertThat(inStock(id)).isTrue();
    }

    @Test
    void anOldEventDoesNotReplaceANewerOne() {
        String id = newProduct("Lamp", "10");
        availabilityChanged(id, false, 7);
        eventually(() -> assertThat(versionOf(id)).isEqualTo(7));
        availabilityChanged(id, true, 3);

        String other = newProduct("Marker", "1"); // handled after the event above, because there is one consumer
        availabilityChanged(other, true, 1);
        eventually(() -> assertThat(inStock(other)).isTrue());
        assertThat(inStock(id)).isFalse();
    }

    private void availabilityChanged(String productId, boolean inStock, int version) {
        receive("availability.changed", """
                {"productId": "%s", "inStock": %s, "version": %d, "aNewField": "is ignored"}"""
                .formatted(productId, inStock, version));
    }

    private int versionOf(String id) {
        return jdbc.sql("select availability_version from product_views where id = ?::uuid").param(id)
                .query(Integer.class).single();
    }

    private boolean inStock(String id) {
        return read(getPublic("/api/v1/products/" + id), "$.inStock");
    }
}
