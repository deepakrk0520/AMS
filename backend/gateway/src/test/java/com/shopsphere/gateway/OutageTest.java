package com.shopsphere.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.TestPropertySource;

import com.shopsphere.common.test.Caller;

/** Nothing listens on port 1, so Redis is down as well. */
@TestPropertySource(properties = { "spring.data.redis.host=localhost", "spring.data.redis.port=1" })
class OutageTest extends GatewayTest {

    private final Caller customer = Caller.customer();

    @Test
    void duringALongOutageTheServiceIsLeftAloneAndTheOthersWork() {
        SERVICES.answers.put("cart-service", StubServices.NONE);
        failingRequests(10);
        int tries = SERVICES.received.size();
        assertThat(tries).isGreaterThanOrEqualTo(30); // three for each request

        failingRequests(5); // now the circuit breaker is open
        assertThat(SERVICES.received).hasSize(tries);

        assertThat(getAs(customer, "/api/v1/orders").getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    private void failingRequests(int count) {
        for (int i = 0; i < count; i++) {
            ResponseEntity<String> response = getAs(customer, "/api/v1/cart");
            assertThat(response.getStatusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
            assertThat(response.getBody()).contains("Please try again in a few minutes", "/api/v1/cart");
        }
    }

    /** Nobody knows whether the first try has worked. */
    @Test
    void aCheckoutIsNeverRepeated() {
        SERVICES.answers.put("order-service", StubServices.NONE);
        assertThat(call(HttpMethod.POST, "/api/v1/checkout", Map.of()).getStatusCode())
                .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
        assertThat(SERVICES.received).hasSize(1);
    }
}
