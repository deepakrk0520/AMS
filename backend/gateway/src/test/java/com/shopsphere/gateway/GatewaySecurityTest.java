package com.shopsphere.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

@TestPropertySource(properties = { "app.rate-limit.requests-per-minute=5",
        "app.cors.allowed-origins=http://shop.example" })
class GatewaySecurityTest extends GatewayTest {

    @Autowired
    private StringRedisTemplate redis;

    @Test
    void aForgedTokenGetsNoFurther() {
        Caller forged = new Caller(null, Caller.admin().token() + "x");
        assertThat(getAs(forged, "/api/v1/admin/orders").getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
        assertThat(SERVICES.received).isEmpty();
    }

    @Test
    void afterTheLogoutAnOldTokenIsRefusedEverywhere() {
        Caller customer = Caller.customer(); // version 0
        assertThat(getAs(customer, "/api/v1/cart").getStatusCode()).isEqualTo(HttpStatus.OK);
        redis.opsForValue().set("session-version:" + customer.id(), "1");
        assertThat(getAs(customer, "/api/v1/cart").getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
    }

    @Test
    void tooManyRequestsOfOneUserAreRefused() {
        Caller busy = Caller.customer();
        for (int i = 0; i < 5; i++) {
            assertThat(getAs(busy, "/api/v1/cart").getStatusCode()).isEqualTo(HttpStatus.OK);
        }
        ResponseEntity<String> refused = getAs(busy, "/api/v1/cart");
        assertThat(refused.getStatusCode()).isEqualTo(HttpStatus.TOO_MANY_REQUESTS);
        assertThat(refused.getHeaders().getFirst("Retry-After")).isEqualTo("60");
        assertThat(refused.getBody()).contains("Too many requests");

        assertThat(getAs(Caller.customer(), "/api/v1/cart").getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    @Test
    void visitorsAreCountedByTheirAddressBehindTheWebServer() {
        for (int i = 0; i < 5; i++) {
            assertThat(getFrom("198.51.100.1").getStatusCode()).isEqualTo(HttpStatus.OK);
        }
        assertThat(getFrom("198.51.100.1").getStatusCode()).isEqualTo(HttpStatus.TOO_MANY_REQUESTS);
        assertThat(getFrom("198.51.100.2").getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    private ResponseEntity<String> getFrom(String address) {
        return call(HttpMethod.GET, "/api/v1/products", Map.of("X-Forwarded-For", address));
    }

    /** With MockMvc, because the HTTP client of Java does not send the header Origin. */
    @Test
    void onlyKnownOriginsAreAllowed() {
        assertThat(preflight("http://shop.example")).hasStatusOk()
                .hasHeader("Access-Control-Allow-Origin", "http://shop.example");
        assertThat(preflight("http://evil.example")).hasStatus(403);
    }

    private MvcTestResult preflight(String origin) {
        return mvc.options().uri("/api/v1/cart").header("Origin", origin)
                .header("Access-Control-Request-Method", "POST").exchange();
    }
}
