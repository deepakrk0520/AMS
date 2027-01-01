package com.shopsphere.identity;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

class AuthApiTest extends IdentityTest {

    private static final String PASSWORD = "s3cret-pass";

    @Autowired
    PasswordEncoder passwordEncoder;
    @Autowired
    StringRedisTemplate redis;

    private final String email = unique("ada") + "@example.com";

    @Test
    void registersAndLogsIn() {
        MvcTestResult registered = register(email.replace("ada", "Ada"), PASSWORD);
        assertThat(registered).hasStatus(201).bodyText().doesNotContain(PASSWORD).doesNotContain("assword");
        assertThat(registered).bodyJson().extractingPath("$.email").isEqualTo(email);

        MvcTestResult loggedIn = login(email, PASSWORD);
        assertThat(loggedIn).hasStatusOk().bodyJson().extractingPath("$.expiresIn").isEqualTo(900);
        Caller ada = new Caller(UUID.fromString(read(loggedIn, "$.user.id")), read(loggedIn, "$.accessToken"));
        assertThat(get(ada, "/api/v1/auth/me")).hasStatusOk()
                .bodyJson().extractingPath("$.role").isEqualTo("CUSTOMER");
    }

    @Test
    void nobodyCanRegisterAsAdmin() {
        MvcTestResult result = postPublic("/api/v1/auth/register", """
                {"firstName": "A", "lastName": "B", "email": "%s", "password": "%s", "role": "ADMIN"}"""
                .formatted(email, PASSWORD));
        assertThat(result).hasStatus(201).bodyJson().extractingPath("$.role").isEqualTo("CUSTOMER");
    }

    @Test
    void emailCanBeRegisteredOnlyOnce() {
        register(email, PASSWORD);
        assertError(register(email, PASSWORD), 409, "Email is already registered");
    }

    @Test
    void invalidRegistrationNamesTheFieldsButNotTheValues() {
        assertThat(register("not-an-email", "short")).hasStatus(400)
                .bodyText().contains("email", "password").doesNotContain("not-an-email").doesNotContain("short\"");
    }

    @Test
    void passwordIsStoredAsBCryptHash() {
        register(email, PASSWORD);
        String hash = users.findByEmail(email).orElseThrow().getPasswordHash();
        assertThat(hash).startsWith("{bcrypt}$2");
        assertThat(passwordEncoder.matches(PASSWORD, hash)).isTrue();
    }

    @Test
    void failedLoginDoesNotSayWhy() {
        register(email, PASSWORD);
        assertError(login(email, "wrong"), 401, "Invalid credentials");
        assertError(login("nobody@example.com", "wrong"), 401, "Invalid credentials");
    }

    @Test
    void tooManyFailedLoginsBlockTheAccountForAWhile() {
        register(email, PASSWORD);
        for (int i = 0; i < 5; i++) {
            assertThat(login(email, "wrong")).hasStatus(401);
        }
        assertError(login(email, PASSWORD), 429, "Too many failed logins. Please try again in a minute");
    }

    @Test
    void logoutTellsTheGatewayWhichTokensHaveEnded() {
        Caller customer = newCustomer();
        assertThat(post(customer, "/api/v1/auth/logout", "")).hasStatus(204);
        assertThat(redis.opsForValue().get("session-version:" + customer.id())).isEqualTo("1");
    }

    @Test
    void disabledCustomerIsLoggedOutAndCannotLogIn() {
        register(email, PASSWORD);
        UUID id = users.findByEmail(email).orElseThrow().getId();
        assertThat(patch(newAdmin(), "/api/v1/admin/customers/" + id + "/status", "{\"enabled\": false}"))
                .hasStatusOk();

        assertThat(login(email, PASSWORD)).hasStatus(401);
        assertThat(redis.opsForValue().get("session-version:" + id)).isEqualTo("1");
    }
}
