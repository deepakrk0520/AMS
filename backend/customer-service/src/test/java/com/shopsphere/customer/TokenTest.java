package com.shopsphere.customer;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.httpBasic;

import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.Test;

import com.shopsphere.common.test.Caller;

/** The checks that the shared library does in every service. */
class TokenTest extends CustomerTest {

    private static final String ME = "/api/v1/customers/me";

    @Test
    void withoutATokenNothingPrivateIsShown() {
        assertThat(mvc.get().uri(ME)).hasStatus(401).hasHeader("WWW-Authenticate", "Bearer")
                .bodyJson().extractingPath("$.message").isEqualTo("Authentication is required");
        assertThat(mvc.get().uri("/api/v1/does-not-exist")).hasStatus(401);
    }

    @Test
    void wrongTokensAreRefused() {
        assertRefused("not.a.token");
        assertRefused(Caller.sign(Caller.claims(unique("x")).claim("roles", List.of("ADMIN")).issuer("somebody-else")));
        assertRefused(Caller.sign(Caller.claims(unique("x")).claim("roles", List.of("ADMIN"))
                .expirationTime(Date.from(Instant.now().minusSeconds(3600)))));
        // Signed by our Keycloak, but for another program.
        assertRefused(Caller.sign(Caller.claims(unique("x")).claim("roles", List.of("ADMIN")).audience("account")));
        String token = newCustomer().token();
        assertRefused(token.substring(0, token.lastIndexOf('.') + 1) + "AAAA");
        // "alg": "none"
        assertRefused("eyJhbGciOiJub25lIn0." + token.split("\\.")[1] + ".");
    }

    private void assertRefused(String token) {
        assertThat(get(new Caller(UUID.randomUUID(), token), ME)).hasStatus(401);
    }

    @Test
    void aServiceIsNotAPerson() {
        assertThat(get(Caller.service(), ME)).hasStatus(403);
    }

    @Test
    void metricsNeedTheirOwnPassword() {
        assertThat(mvc.get().uri("/actuator/metrics")).hasStatus(401);
        assertThat(get(Caller.admin(), "/actuator/metrics")).hasStatus(401);
        assertThat(mvc.get().uri("/actuator/metrics").with(httpBasic("prometheus", "test-password")))
                .hasStatusOk();
        assertThat(mvc.get().uri("/actuator/health")).hasStatusOk();
        assertThat(get(Caller.admin(), "/actuator/env")).hasStatus(404);
    }
}
