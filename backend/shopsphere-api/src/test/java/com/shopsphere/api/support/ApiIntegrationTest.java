package com.shopsphere.api.support;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.jayway.jsonpath.JsonPath;
import com.shopsphere.api.security.JwtService;
import com.shopsphere.api.security.Role;
import com.shopsphere.api.user.User;
import com.shopsphere.api.user.UserRepository;

/**
 * Base for tests that call the real API: security, services and PostgreSQL included.
 *
 * <p>Uses the docker-compose PostgreSQL and RabbitMQ, but a separate {@code api_test} schema and separate
 * queues, so development data is never touched. Every test creates its own customers and products, so rows left by earlier runs
 * do not matter.
 */
@SpringBootTest(properties = {
        "app.security.jwt.secret=test-only-secret-test-only-secret-0123456789",
        "app.messaging.exchange=api-test.events",
        "app.messaging.payment-queue=api-test.payments",
        "app.messaging.retry-delay-ms=1000",
        "spring.datasource.hikari.schema=api_test",
        "spring.datasource.hikari.maximum-pool-size=5",
        "spring.flyway.default-schema=api_test",
        "spring.jpa.properties.hibernate.default_schema=api_test" })
@AutoConfigureMockMvc
public abstract class ApiIntegrationTest {

    @Autowired
    protected MockMvcTester mvc;
    @Autowired
    private JwtService jwtService;
    @Autowired
    private UserRepository users;

    /** A signed-in user. */
    public record Caller(UUID id, String email, String token) {
    }

    protected Caller newCustomer() {
        return newUser(Role.CUSTOMER);
    }

    protected Caller newAdmin() {
        return newUser(Role.ADMIN);
    }

    private Caller newUser(Role role) {
        User user = users.save(new User("Test", "User", unique("user") + "@example.com", "unused", role));
        return new Caller(user.getId(), user.getEmail(), jwtService.issue(user.getEmail(), role).value());
    }

    protected static String unique(String prefix) {
        return prefix + "-" + UUID.randomUUID();
    }

    // --- HTTP

    protected MvcTestResult get(Caller caller, String path) {
        return send(HttpMethod.GET, caller, path, "");
    }

    protected MvcTestResult post(Caller caller, String path, String json) {
        return send(HttpMethod.POST, caller, path, json);
    }

    protected MvcTestResult put(Caller caller, String path, String json) {
        return send(HttpMethod.PUT, caller, path, json);
    }

    protected MvcTestResult patch(Caller caller, String path, String json) {
        return send(HttpMethod.PATCH, caller, path, json);
    }

    protected MvcTestResult delete(Caller caller, String path) {
        return send(HttpMethod.DELETE, caller, path, "");
    }

    private MvcTestResult send(HttpMethod method, Caller caller, String path, String json) {
        return mvc.method(method).uri("/api/v1" + path)
                .header("Authorization", "Bearer " + caller.token())
                .contentType(MediaType.APPLICATION_JSON).content(json)
                .exchange();
    }

    protected MvcTestResult checkout(Caller caller, String idempotencyKey, String addressId, String paymentToken) {
        return mvc.post().uri("/api/v1/checkout")
                .header("Authorization", "Bearer " + caller.token())
                .header("Idempotency-Key", idempotencyKey)
                .contentType(MediaType.APPLICATION_JSON)
                .content("""
                        {"addressId": "%s", "paymentToken": "%s"}""".formatted(addressId, paymentToken))
                .exchange();
    }

    protected static <T> T read(MvcTestResult result, String path) {
        return JsonPath.read(new String(result.getResponse().getContentAsByteArray()), path);
    }

    // --- Test data, created through the API

    protected String newCategory(Caller admin) {
        MvcTestResult result = post(admin, "/admin/categories", """
                {"name": "%s"}""".formatted(unique("category")));
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    protected String newProduct(Caller admin, String name, String price, int stock) {
        MvcTestResult result = post(admin, "/admin/products", productJson(unique("sku"), name, price,
                newCategory(admin)));
        assertThat(result).hasStatus(201);
        String id = read(result, "$.id");
        assertThat(post(admin, "/admin/inventory/" + id + "/adjustments", """
                {"change": %d}""".formatted(stock))).hasStatusOk();
        return id;
    }

    protected static String productJson(String sku, String name, String price, String categoryId) {
        return """
                {"sku": "%s", "name": "%s", "price": %s, "categoryId": "%s"}"""
                .formatted(sku, name, price, categoryId);
    }

    protected static final String ADDRESS = """
            {"line1": "1 Main Street", "city": "Pune", "state": "MH", "postalCode": "411001", "country": "India"}""";

    protected String newAddress(Caller customer) {
        MvcTestResult result = post(customer, "/customers/me/addresses", ADDRESS);
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    protected void addToCart(Caller customer, String productId, int quantity) {
        assertThat(post(customer, "/cart/items", """
                {"productId": "%s", "quantity": %d}""".formatted(productId, quantity))).hasStatusOk();
    }

    /** Buys the product and returns the order id. */
    protected String newOrder(Caller customer, String productId, int quantity) {
        addToCart(customer, productId, quantity);
        MvcTestResult result = checkout(customer, unique("key"), newAddress(customer), "tok_visa");
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    protected int stockOf(String productId) {
        return read(mvc.get().uri("/api/v1/products/" + productId + "/availability").exchange(), "$.quantity");
    }

    protected static void assertError(MvcTestResult result, int status, String message) {
        assertThat(result).hasStatus(status);
        assertThat(result).bodyJson().extractingPath("$.status").isEqualTo(status);
        assertThat(result).bodyJson().extractingPath("$.message").isEqualTo(message);
    }
}
