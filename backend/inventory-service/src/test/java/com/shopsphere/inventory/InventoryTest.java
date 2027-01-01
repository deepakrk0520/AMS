package com.shopsphere.inventory;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.EventServiceTest;

abstract class InventoryTest extends EventServiceTest {

    static final Caller ADMIN = Caller.admin();

    @Autowired
    ProductCopies products;

    /** As if the event from catalog-service had been handled. */
    String newProduct(String name, int stock) {
        UUID id = UUID.randomUUID();
        products.update(new ProductCopies.ProductChanged(id, unique("sku"), name, 0));
        if (stock > 0) {
            assertThat(adjust(id.toString(), stock)).hasStatusOk();
        }
        return id.toString();
    }

    MvcTestResult adjust(String productId, int change) {
        return post(ADMIN, "/api/v1/admin/inventory/" + productId + "/adjustments", """
                {"change": %d}""".formatted(change));
    }

    int stockOf(String productId) {
        return read(mvc.get().uri("/api/v1/products/" + productId + "/availability").exchange(), "$.quantity");
    }
}
