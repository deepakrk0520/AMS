package com.shopsphere.api.inventory;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class InventoryApiTest extends ApiIntegrationTest {

    @Test
    void newProductStartsWithoutStock() {
        Caller admin = newAdmin();
        MvcTestResult product = post(admin, "/admin/products",
                productJson(unique("sku"), "New", "10", newCategory(admin)));

        MvcTestResult availability = mvc.get()
                .uri("/api/v1/products/" + read(product, "$.id") + "/availability").exchange();
        assertThat(availability).hasStatusOk();
        assertThat(availability).bodyJson().extractingPath("$.quantity").isEqualTo(0);
        assertThat(availability).bodyJson().extractingPath("$.inStock").isEqualTo(false);
    }

    @Test
    void stockIsReceivedAndWrittenOff() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Cable", "3", 10);

        MvcTestResult result = post(admin, "/admin/inventory/" + id + "/adjustments", "{\"change\": -4}");

        assertThat(result).hasStatusOk().bodyJson().extractingPath("$.quantity").isEqualTo(6);
    }

    @Test
    void stockCannotGoBelowZero() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Cable", "3", 2);

        assertError(post(admin, "/admin/inventory/" + id + "/adjustments", "{\"change\": -3}"), 409,
                "Only 2 of Cable in stock");
        assertThat(stockOf(id)).isEqualTo(2);
    }

    @Test
    void reorderLevelFlagsLowStock() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Battery", "2", 5);
        assertThat(get(admin, "/admin/inventory/" + id)).bodyJson().extractingPath("$.lowStock").isEqualTo(false);

        assertThat(put(admin, "/admin/inventory/" + id + "/reorder-level", "{\"reorderLevel\": 5}")).hasStatusOk();

        assertThat(get(admin, "/admin/inventory/" + id)).bodyJson().extractingPath("$.lowStock").isEqualTo(true);
        assertThat(get(admin, "/admin/inventory?lowStock=true")).hasStatusOk()
                .bodyJson().extractingPath("$.content[0].lowStock").isEqualTo(true);
    }

    @Test
    void unknownProductIsNotFound() {
        String missing = "00000000-0000-0000-0000-000000000000";
        assertError(post(newAdmin(), "/admin/inventory/" + missing + "/adjustments", "{\"change\": 1}"), 404,
                "Product " + missing + " was not found");
    }
}
