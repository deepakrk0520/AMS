package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

class ProductApiTest extends CatalogTest {

    private static final String PRODUCTS = "/api/v1/products";
    private static final String ADMIN_PRODUCTS = "/api/v1/admin/products";

    @Test
    void aCachedProductShowsEveryChangeAtOnce() {
        String categoryId = newCategory();
        String id = newProduct("Lamp", "10", categoryId);
        String page = PRODUCTS + "/" + id;
        assertThat(getPublic(page)).bodyJson().extractingPath("$.name").isEqualTo("Lamp");

        put(ADMIN, ADMIN_PRODUCTS + "/" + id, productJson(unique("sku"), "Desk lamp", "10", categoryId));
        assertThat(getPublic(page)).bodyJson().extractingPath("$.name").isEqualTo("Desk lamp");

        String newName = unique("Lighting");
        put(ADMIN, "/api/v1/admin/categories/" + categoryId, "{\"name\": \"%s\"}".formatted(newName));
        assertThat(getPublic(page)).bodyJson().extractingPath("$.category.name").isEqualTo(newName);

        patch(ADMIN, ADMIN_PRODUCTS + "/" + id + "/status", "{\"active\": false}");
        assertThat(getPublic(page)).hasStatus(404);
        patch(ADMIN, ADMIN_PRODUCTS + "/" + id + "/status", "{\"active\": true}");
        assertThat(getPublic(page)).hasStatusOk();
    }

    @Test
    void anyoneCanBrowseAndSearch() {
        String name = unique("Lamp");
        String id = newProduct(name, "19.99");

        MvcTestResult search = getPublic(PRODUCTS + "?search=" + name.toUpperCase());
        assertThat(ids(search)).containsExactly(id);
        assertThat(search).bodyJson().extractingPath("$.page.totalElements").isEqualTo(1);
        assertThat(search).bodyJson().extractingPath("$.content[0].price").isEqualTo(19.99);
    }

    @Test
    void searchFiltersByCategory() {
        String categoryId = newCategory();
        String id = newProduct("Chair", "50", categoryId);
        newProduct("Chair", "60");
        assertThat(ids(getPublic(PRODUCTS + "?categoryId=" + categoryId))).containsExactly(id);
    }

    @Test
    void duplicateSkuIsRejected() {
        String json = productJson(unique("sku"), "Pen", "1", newCategory());
        assertThat(post(ADMIN, ADMIN_PRODUCTS, json)).hasStatus(201);
        assertError(post(ADMIN, ADMIN_PRODUCTS, json), 409, "The request conflicts with existing data");
    }

    @Test
    void categoryWithProductsCannotBeDeleted() {
        String used = newCategory();
        newProduct("Mug", "5", used);
        assertThat(delete(ADMIN, "/api/v1/admin/categories/" + used)).hasStatus(409);
        assertThat(delete(ADMIN, "/api/v1/admin/categories/" + newCategory())).hasStatus(204);
    }

    @Test
    void checkoutAsksForSeveralProductsIncludingInactiveOnes() {
        String pen = newProduct("Pen", "1.20");
        String old = newProduct("Old", "2");
        patch(ADMIN, ADMIN_PRODUCTS + "/" + old + "/status", "{\"active\": false}");

        MvcTestResult found = get(Caller.service(), "/internal/products?ids=" + pen + "," + old);
        List<Boolean> active = read(found, "$[*].active");
        assertThat(active).containsExactlyInAnyOrder(true, false);
    }

    @Test
    void mistakesOfTheCallerAreExplained() {
        assertError(post(ADMIN, ADMIN_PRODUCTS, """
                {"sku": "", "name": "Free lunch", "price": 0}"""), 400,
                "Validation failed: categoryId must not be null; "
                        + "price must be greater than or equal to 0.01; sku must not be blank");
        assertError(post(ADMIN, "/api/v1/admin/categories", "{oops"), 400, "Request body is missing or malformed");
        assertError(getPublic(PRODUCTS + "/42"), 400, "Invalid value for 'id'");
        assertError(getPublic(PRODUCTS + "?sort=colour"), 400, "Unknown sort field");
        String missing = "00000000-0000-0000-0000-000000000000";
        assertError(getPublic(PRODUCTS + "/" + missing), 404, "Product " + missing + " was not found");
    }

    @Test
    void oddInputNeverCausesAnErrorOfTheServer() {
        for (String query : List.of("sort=description", "sort=price%3Bdrop%20table%20products", "page=-1", "size=abc",
                "categoryId=1%27%20or%20%271%27=%271", "search=%00", "search=%25%27--")) {
            MvcTestResult result = mvc.get().uri(URI.create(PRODUCTS + "?" + query)).exchange();
            assertThat(result.getResponse().getStatus()).as(query).isLessThan(500);
        }
    }

    private static List<String> ids(MvcTestResult page) {
        return read(page, "$.content[*].id");
    }
}
