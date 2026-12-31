package com.shopsphere.api.auth;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class LoginAttemptsTest extends ApiIntegrationTest {

    @Test
    void afterFiveFailuresTheAccountIsLockedForAMoment() {
        String email = unique("guess") + "@example.com";
        assertThat(send("register", """
                {"firstName": "A", "lastName": "B", "email": "%s", "password": "Right-Pass-1"}""".formatted(email)))
                .hasStatus(201);
        for (int i = 0; i < 5; i++) {
            assertThat(login(email, "Wrong-Pass-1")).hasStatus(401);
        }
        assertError(login(email, "Right-Pass-1"), 429, "Too many failed logins. Please try again in a minute");
    }

    @Test
    void aSuccessfulLoginResetsTheCounter() {
        String email = unique("typo") + "@example.com";
        send("register", """
                {"firstName": "A", "lastName": "B", "email": "%s", "password": "Right-Pass-1"}""".formatted(email));
        for (int round = 0; round < 2; round++) {
            for (int i = 0; i < 4; i++) {
                assertThat(login(email, "Wrong-Pass-1")).hasStatus(401);
            }
            assertThat(login(email, "Right-Pass-1")).hasStatusOk();
        }
    }

    private MvcTestResult login(String email, String password) {
        return send("login", """
                {"email": "%s", "password": "%s"}""".formatted(email, password));
    }

    private MvcTestResult send(String path, String json) {
        return mvc.post().uri("/api/v1/auth/" + path).contentType(MediaType.APPLICATION_JSON).content(json).exchange();
    }
}
