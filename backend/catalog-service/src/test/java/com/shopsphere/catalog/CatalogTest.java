package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;

import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.EventServiceTest;

abstract class CatalogTest extends EventServiceTest {

    static final Caller ADMIN = Caller.admin();

    String newCategory() {
        MvcTestResult result = post(ADMIN, "/api/v1/admin/categories", """
                {"name": "%s"}""".formatted(unique("category")));
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    String newProduct(String name, String price) {
        return newProduct(name, price, newCategory());
    }

    String newProduct(String name, String price, String categoryId) {
        MvcTestResult result = post(ADMIN, "/api/v1/admin/products",
                productJson(unique("sku"), name, price, categoryId));
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    static String productJson(String sku, String name, String price, String categoryId) {
        return """
                {"sku": "%s", "name": "%s", "price": %s, "categoryId": "%s"}"""
                .formatted(sku, name, price, categoryId);
    }

    MvcTestResult getPublic(String path) {
        return mvc.get().uri(path).exchange();
    }
}
