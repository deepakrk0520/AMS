package com.shopsphere.api.product;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class ProductApiTest extends ApiIntegrationTest {

    @Test
    void aCachedProductShowsEveryChangeAtOnce() {
        Caller admin = newAdmin();
        String categoryId = newCategory(admin);
        String id = read(post(admin, "/admin/products", productJson(unique("sku"), "Lamp", "10", categoryId)), "$.id");
        assertThat(get(admin, "/products/" + id)).bodyJson().extractingPath("$.name").isEqualTo("Lamp");

        put(admin, "/admin/products/" + id, productJson(unique("sku"), "Desk lamp", "10", categoryId));
        assertThat(get(admin, "/products/" + id)).bodyJson().extractingPath("$.name").isEqualTo("Desk lamp");

        String newName = unique("Lighting");
        put(admin, "/admin/categories/" + categoryId, "{\"name\": \"%s\"}".formatted(newName));
        assertThat(get(admin, "/products/" + id)).bodyJson().extractingPath("$.category.name").isEqualTo(newName);

        patch(admin, "/admin/products/" + id + "/status", "{\"active\": false}");
        assertThat(get(admin, "/products/" + id)).hasStatus(404);
    }

    @Test
    void anyoneCanBrowseActiveProducts() {
        Caller admin = newAdmin();
        String name = unique("Lamp");
        String id = newProduct(admin, name, "19.99", 5);

        MvcTestResult search = mvc.get().uri("/api/v1/products?search=" + name.toUpperCase()).exchange();
        assertThat(search).hasStatusOk();
        assertThat(ids(search)).containsExactly(id);
        assertThat(search).bodyJson().extractingPath("$.page.totalElements").isEqualTo(1);

        MvcTestResult product = mvc.get().uri("/api/v1/products/" + id).exchange();
        assertThat(product).hasStatusOk().bodyJson().extractingPath("$.price").isEqualTo(19.99);
    }

    @Test
    void searchFiltersByCategory() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Chair", "50", 1);
        newProduct(admin, "Chair", "60", 1);
        String categoryId = read(get(admin, "/products/" + id), "$.category.id");

        assertThat(ids(get(admin, "/products?categoryId=" + categoryId))).containsExactly(id);
    }

    @Test
    void deactivatedProductDisappearsFromTheShopAndCanReturn() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Old phone", "100", 1);

        assertThat(patch(admin, "/admin/products/" + id + "/status", "{\"active\": false}")).hasStatusOk();
        assertThat(get(admin, "/products/" + id)).hasStatus(404);

        assertThat(patch(admin, "/admin/products/" + id + "/status", "{\"active\": true}")).hasStatusOk();
        assertThat(get(admin, "/products/" + id)).hasStatusOk();
    }

    @Test
    void adminUpdatesProduct() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Desk", "200", 1);

        MvcTestResult updated = put(admin, "/admin/products/" + id,
                productJson(unique("sku"), "Standing desk", "249.50", newCategory(admin)));

        assertThat(updated).hasStatusOk();
        assertThat(updated).bodyJson().extractingPath("$.name").isEqualTo("Standing desk");
        assertThat(updated).bodyJson().extractingPath("$.price").isEqualTo(249.50);
    }

    @Test
    void duplicateSkuIsRejected() {
        Caller admin = newAdmin();
        String json = productJson(unique("sku"), "Pen", "1", newCategory(admin));

        assertThat(post(admin, "/admin/products", json)).hasStatus(201);
        assertError(post(admin, "/admin/products", json), 409, "The request conflicts with existing data");
    }

    @Test
    void categoryWithProductsCannotBeDeleted() {
        Caller admin = newAdmin();
        String used = read(get(admin, "/products/" + newProduct(admin, "Mug", "5", 1)), "$.category.id");
        String unused = newCategory(admin);

        assertThat(delete(admin, "/admin/categories/" + used)).hasStatus(409);
        assertThat(delete(admin, "/admin/categories/" + unused)).hasStatus(204);
    }

    @Test
    void customersCannotManageTheCatalogue() {
        assertThat(post(newCustomer(), "/admin/categories", "{\"name\": \"x\"}")).hasStatus(403);
        assertThat(mvc.post().uri("/api/v1/admin/products").exchange()).hasStatus(401);
    }

    private static List<String> ids(MvcTestResult page) {
        return read(page, "$.content[*].id");
    }
}
