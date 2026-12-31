package com.shopsphere.api.exception;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

/** Every kind of bad request gets the ApiError body with a message a client can show. */
class ErrorResponseApiTest extends ApiIntegrationTest {

    @Test
    void invalidFieldsAreListedTogether() {
        MvcTestResult result = post(newAdmin(), "/admin/products", """
                {"sku": "", "name": "Free lunch", "price": 0}""");

        assertError(result, 400, "Validation failed: categoryId must not be null; "
                + "price must be greater than or equal to 0.01; sku must not be blank");
        assertThat(result).bodyJson().extractingPath("$.path").isEqualTo("/api/v1/admin/products");
    }

    @Test
    void cartQuantityHasLimits() {
        assertError(put(newCustomer(), "/cart/items/00000000-0000-0000-0000-000000000000", "{\"quantity\": 100}"),
                400, "Validation failed: quantity must be less than or equal to 99");
    }

    @Test
    void malformedJsonDoesNotExposeInternals() {
        assertError(post(newAdmin(), "/admin/categories", "{oops"), 400, "Request body is missing or malformed");
    }

    @Test
    void unknownEnumValueIsMalformed() {
        assertError(patch(newAdmin(), "/admin/orders/00000000-0000-0000-0000-000000000000/status",
                "{\"status\": \"LOST\"}"), 400, "Request body is missing or malformed");
    }

    @Test
    void idMustBeAUuid() {
        assertError(mvc.get().uri("/api/v1/products/42").exchange(), 400, "Invalid value for 'id'");
    }

    @Test
    void unknownSortFieldIsRejected() {
        assertError(mvc.get().uri("/api/v1/products?sort=colour").exchange(), 400, "Unknown sort field");
        assertError(get(newCustomer(), "/orders?sort=colour"), 400, "Unknown sort field");
    }

    @Test
    void missingResourceIsNamed() {
        String id = "00000000-0000-0000-0000-000000000000";
        assertError(mvc.get().uri("/api/v1/products/" + id).exchange(), 404, "Product " + id + " was not found");
    }
}
