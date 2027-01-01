package com.shopsphere.identity;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.httpBasic;

import java.time.Instant;
import java.util.Date;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

/** The checks that the shared library does in every service, and the tokens for services. */
class TokenTest extends IdentityTest {

    private static final String ME = "/api/v1/auth/me";

    @Test
    void withoutATokenNothingPrivateIsShown() {
        assertThat(mvc.get().uri(ME)).hasStatus(401).hasHeader("WWW-Authenticate", "Bearer")
                .bodyJson().extractingPath("$.message").isEqualTo("Authentication is required");
        assertThat(mvc.get().uri("/api/v1/does-not-exist")).hasStatus(401);
    }

    @Test
    void wrongTokensAreRefused() {
        assertRefused("not.a.token");
        assertRefused(Caller.sign(Caller.claims(unique("x")).claim("role", "ADMIN").issuer("somebody-else")));
        assertRefused(Caller.sign(Caller.claims(unique("x")).claim("role", "ADMIN")
                .expirationTime(Date.from(Instant.now().minusSeconds(3600)))));
        String token = newCustomer().token();
        assertRefused(token.substring(0, token.lastIndexOf('.') + 1) + "AAAA");
        // "alg": "none"
        assertRefused("eyJhbGciOiJub25lIn0." + token.split("\\.")[1] + ".");
    }

    private void assertRefused(String token) {
        assertThat(get(new Caller(UUID.randomUUID(), token), ME)).hasStatus(401);
    }

    @Test
    void publishesOnlyThePublicKey() {
        assertThat(mvc.get().uri("/oauth2/jwks")).hasStatusOk()
                .bodyText().contains("\"n\":").doesNotContain("\"d\":").doesNotContain("\"p\":");
    }

    @Test
    void orderServiceGetsATokenForInternalEndpoints() {
        MvcTestResult result = requestToken("test-secret-test-secret-test-secret");
        assertThat(result).hasStatusOk();
        Caller service = new Caller(null, read(result, "$.access_token"));

        Caller customer = newCustomer();
        assertThat(get(service, "/internal/customers/%s/addresses/%s"
                .formatted(customer.id(), newAddress(customer)))).hasStatusOk();
        assertThat(get(service, ME)).as("a service is not a person").hasStatus(403);
    }

    @Test
    void wrongSecretGetsNoToken() {
        assertThat(requestToken("wrong")).hasStatus(401);
    }

    private MvcTestResult requestToken(String secret) {
        return mvc.post().uri("/oauth2/token").with(httpBasic("order-service", secret))
                .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                .param("grant_type", "client_credentials").param("scope", "internal").exchange();
    }

    @Test
    void metricsNeedTheirOwnPassword() {
        assertThat(mvc.get().uri("/actuator/metrics")).hasStatus(401);
        assertThat(get(newAdmin(), "/actuator/metrics")).hasStatus(401);
        assertThat(mvc.get().uri("/actuator/metrics").with(httpBasic("prometheus", "test-password")))
                .hasStatusOk();
        assertThat(mvc.get().uri("/actuator/health")).hasStatusOk();
        assertThat(get(newAdmin(), "/actuator/env")).hasStatus(404);
    }
}
