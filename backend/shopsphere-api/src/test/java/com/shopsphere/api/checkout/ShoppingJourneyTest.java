package com.shopsphere.api.checkout;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

/** The whole customer journey, starting from a real registration and login. */
class ShoppingJourneyTest extends ApiIntegrationTest {

    @Test
    void fromRegistrationToDelivery() {
        Caller admin = newAdmin();
        String name = unique("Headphones");
        newProduct(admin, name, "99.90", 2);

        Caller customer = registerAndLogin();
        String productId = read(mvc.get().uri("/api/v1/products?search=" + name).exchange(), "$.content[0].id");
        addToCart(customer, productId, 1);
        MvcTestResult order = checkout(customer, unique("key"), newAddress(customer), "tok_visa");
        assertThat(order).hasStatus(201);
        String orderId = read(order, "$.id");

        for (String status : new String[] { "SHIPPED", "DELIVERED" }) {
            assertThat(patch(admin, "/admin/orders/" + orderId + "/status", """
                    {"status": "%s"}""".formatted(status))).hasStatusOk();
        }
        assertThat(get(customer, "/orders")).bodyJson().extractingPath("$.content[0].status").isEqualTo("DELIVERED");
        assertThat(stockOf(productId)).isEqualTo(1);
    }

    private Caller registerAndLogin() {
        String email = unique("journey") + "@example.com";
        MvcTestResult registered = publicPost("/api/v1/auth/register", """
                {"firstName": "Ada", "lastName": "Lovelace", "email": "%s", "password": "test-password"}"""
                .formatted(email));
        assertThat(registered).hasStatus(201);
        MvcTestResult login = publicPost("/api/v1/auth/login", """
                {"email": "%s", "password": "test-password"}""".formatted(email));
        assertThat(login).hasStatusOk();
        return new Caller(UUID.fromString(read(registered, "$.id")), email, read(login, "$.accessToken"));
    }

    private MvcTestResult publicPost(String path, String json) {
        return mvc.post().uri(path).contentType(MediaType.APPLICATION_JSON).content(json).exchange();
    }
}
