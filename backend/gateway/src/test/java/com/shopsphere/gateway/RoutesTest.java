package com.shopsphere.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;

import com.shopsphere.common.test.Caller;
import com.shopsphere.gateway.StubServices.Answer;
import com.shopsphere.gateway.StubServices.Received;

class RoutesTest extends GatewayTest {

    @ParameterizedTest
    @CsvSource(delimiter = '|', textBlock = """
            /api/v1/auth/login                       | identity-service
            /api/v1/customers/me                     | identity-service
            /api/v1/admin/customers?enabled=true     | identity-service
            /api/v1/products?search=red%20lamp       | catalog-service
            /api/v1/products/7                       | catalog-service
            /api/v1/categories                       | catalog-service
            /api/v1/admin/products                   | catalog-service
            /api/v1/admin/categories/7               | catalog-service
            /api/v1/products/7/availability          | inventory-service
            /api/v1/admin/inventory                  | inventory-service
            /api/v1/cart                             | cart-service
            /api/v1/cart/items/7                     | cart-service
            /api/v1/checkout                         | order-service
            /api/v1/orders                           | order-service
            /api/v1/orders/7/cancel                  | order-service
            /api/v1/admin/orders/7/status            | order-service
            /api/v1/orders/7/payment                 | payment-service
            """)
    void everyPathReachesItsService(String path, String service) {
        assertThat(get(path).getBody()).contains(service);
        assertThat(SERVICES.received).singleElement().satisfies(request -> {
            assertThat(request.service()).isEqualTo(service);
            assertThat(request.path()).isEqualTo(path);
        });
    }

    @ParameterizedTest
    @ValueSource(strings = { "/internal/products?ids=1", "/oauth2/token", "/oauth2/jwks", "/actuator/env",
            "/api/v1/unknown", "/api/v1/admin/faults/unknown-service/ERRORS" })
    void whatIsNotForTheOutsideDoesNotExist(String path) {
        assertThat(get(path).getStatusCode().value()).isEqualTo(404);
        assertThat(SERVICES.received).isEmpty();
    }

    @Test
    void eachServiceHasItsOwnFaults() {
        call(HttpMethod.PUT, "/api/v1/admin/faults/payment-service/PAYMENT_OUTAGE?seconds=5", Map.of());
        get("/api/v1/admin/faults/cart-service");
        assertThat(SERVICES.received).extracting(Received::service).containsExactly("payment-service", "cart-service");
        assertThat(SERVICES.received).extracting(Received::path)
                .containsExactly("/api/v1/admin/faults/PAYMENT_OUTAGE?seconds=5", "/api/v1/admin/faults");
    }

    @Test
    void theServiceLearnsWhoCallsAndWhichRequestItIs() {
        Caller customer = Caller.customer();
        ResponseEntity<String> response = call(HttpMethod.GET, "/api/v1/cart",
                Map.of("Authorization", "Bearer " + customer.token(), "X-Request-Id", "my-request"));

        Received request = SERVICES.received.getFirst();
        assertThat(request.header("Authorization")).isEqualTo("Bearer " + customer.token());
        assertThat(request.header("X-Request-Id")).isEqualTo("my-request");
        assertThat(request.header("traceparent")).isNotNull();
        assertThat(response.getHeaders().get("X-Request-Id")).containsExactly("my-request");
    }

    /** An error of a service stays visible, and is not hidden by a second try. */
    @Test
    void theAnswerOfAServiceIsPassedOn() {
        SERVICES.answers.put("catalog-service", new Answer(500, "{\"message\": \"An unexpected error occurred\"}"));
        ResponseEntity<String> response = get("/api/v1/categories");
        assertThat(response.getStatusCode().value()).isEqualTo(500);
        assertThat(response.getBody()).contains("An unexpected error occurred");
        assertThat(SERVICES.received).hasSize(1);
    }

    @Test
    void healthIsPublic() {
        assertThat(get("/api/v1/health").getBody()).contains("UP");
        assertThat(get("/actuator/health").getStatusCode().value()).isEqualTo(200);
    }

    @Test
    void theOrderPageNeedsOneRequest() {
        SERVICES.answers.put("order-service", new Answer(200, "{\"id\": \"7\"}"));
        SERVICES.answers.put("payment-service", new Answer(200, "{\"status\": \"CAPTURED\"}"));
        assertThat(getAs(Caller.customer(), "/api/v1/orders/7/details").getBody())
                .isEqualTo("{\"order\":{\"id\":\"7\"},\"payment\":{\"status\":\"CAPTURED\"}}");
        assertThat(SERVICES.received).allSatisfy(request -> assertThat(request.header("Authorization")).isNotNull());
    }

    @Test
    void theOrderPageWorksWithoutPayment() {
        SERVICES.answers.put("order-service", new Answer(200, "{\"id\": \"7\"}"));
        SERVICES.answers.put("payment-service", new Answer(503, "{}"));
        assertThat(getAs(Caller.customer(), "/api/v1/orders/7/details").getBody())
                .isEqualTo("{\"order\":{\"id\":\"7\"},\"payment\":null}");
    }

    @Test
    void theOrderOfAnotherCustomerIsNotFound() {
        SERVICES.answers.put("order-service", new Answer(404, "{\"message\": \"Order 7 was not found\"}"));
        ResponseEntity<String> response = getAs(Caller.customer(), "/api/v1/orders/7/details");
        assertThat(response.getStatusCode().value()).isEqualTo(404);
        assertThat(response.getBody()).contains("Order 7 was not found");
    }
}
