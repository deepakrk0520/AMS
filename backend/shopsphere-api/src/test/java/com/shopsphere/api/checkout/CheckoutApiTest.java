package com.shopsphere.api.checkout;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class CheckoutApiTest extends ApiIntegrationTest {

    @Test
    void checkoutCreatesPaidOrderTakesStockAndEmptiesCart() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String shirt = newProduct(admin, "Shirt", "20.00", 10);
        String socks = newProduct(admin, "Socks", "4.50", 10);
        addToCart(customer, shirt, 1);
        addToCart(customer, socks, 2);

        MvcTestResult order = checkout(customer, unique("key"), newAddress(customer), "tok_visa");

        assertThat(order).hasStatus(201);
        assertThat(order).bodyJson().extractingPath("$.status").isEqualTo("PAID");
        assertThat(order).bodyJson().extractingPath("$.total").isEqualTo(29.0);
        assertThat(order).bodyJson().extractingPath("$.shippingAddress.city").isEqualTo("Pune");
        assertThat(order).bodyJson().extractingPath("$.createdAt").isNotNull();
        assertThat(get(customer, "/orders/" + read(order, "$.id") + "/payment"))
                .hasStatusOk().bodyJson().extractingPath("$.status").isEqualTo("CAPTURED");
        assertThat(stockOf(shirt)).isEqualTo(9);
        assertThat(stockOf(socks)).isEqualTo(8);
        assertThat(cartOf(customer)).isEmpty();
    }

    @Test
    void repeatingACheckoutReturnsTheSameOrder() {
        Caller customer = newCustomer();
        String productId = newProduct(newAdmin(), "Shirt", "20", 10);
        addToCart(customer, productId, 1);
        String key = unique("key");
        String addressId = newAddress(customer);

        String first = read(checkout(customer, key, addressId, "tok_visa"), "$.id");
        String second = read(checkout(customer, key, addressId, "tok_visa"), "$.id");

        assertThat(second).isEqualTo(first);
        assertThat(stockOf(productId)).isEqualTo(9);
    }

    @Test
    void declinedPaymentIsUndoneAndCanBeRetried() {
        Caller customer = newCustomer();
        String productId = newProduct(newAdmin(), "Shirt", "20", 10);
        addToCart(customer, productId, 1);
        String key = unique("key");
        String addressId = newAddress(customer);

        assertError(checkout(customer, key, addressId, "tok_declined"), 402, "Payment declined: card was declined");
        assertThat(stockOf(productId)).isEqualTo(10);
        assertThat(cartOf(customer)).hasSize(1);
        assertThat(statusesOf(customer)).containsExactly("PAYMENT_FAILED");

        assertThat(checkout(customer, key, addressId, "tok_visa")).hasStatus(201);
        assertThat(statusesOf(customer)).containsExactly("PAID", "PAYMENT_FAILED");
        assertThat(stockOf(productId)).isEqualTo(9);
    }

    @Test
    void insufficientStockForOneItemRollsBackTheOthers() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String plenty = newProduct(admin, "Plenty", "1", 10);
        String scarce = newProduct(admin, "Scarce", "1", 1);
        addToCart(customer, plenty, 2);
        addToCart(customer, scarce, 2);

        assertError(checkout(customer, unique("key"), newAddress(customer), "tok_visa"), 409,
                "Only 1 of Scarce in stock");
        assertThat(stockOf(plenty)).isEqualTo(10);
        assertThat(cartOf(customer)).hasSize(2);
    }

    @Test
    void productDeactivatedAfterItWasAddedIsRejected() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String productId = newProduct(admin, "Recalled toy", "10", 10);
        addToCart(customer, productId, 1);
        patch(admin, "/admin/products/" + productId + "/status", "{\"active\": false}");

        assertError(checkout(customer, unique("key"), newAddress(customer), "tok_visa"), 409,
                "Recalled toy is no longer available");
    }

    @Test
    void emptyCartIsRejected() {
        Caller customer = newCustomer();
        assertError(checkout(customer, unique("key"), newAddress(customer), "tok_visa"), 409, "Cart is empty");
    }

    @Test
    void anotherCustomersAddressIsRejected() {
        Caller customer = newCustomer();
        addToCart(customer, newProduct(newAdmin(), "Shirt", "20", 10), 1);

        assertThat(checkout(customer, unique("key"), newAddress(newCustomer()), "tok_visa")).hasStatus(404);
    }

    @Test
    void idempotencyKeyIsRequired() {
        Caller customer = newCustomer();
        assertThat(post(customer, "/checkout", "{}")).hasStatus(400);
        assertThat(mvc.post().uri("/api/v1/checkout").header("Authorization", "Bearer " + customer.token())
                .header("Idempotency-Key", " ").contentType(MediaType.APPLICATION_JSON)
                .content("""
                        {"addressId": "%s", "paymentToken": "tok_visa"}""".formatted(newAddress(customer)))
                .exchange()).hasStatus(400)
                .bodyJson().extractingPath("$.message")
                .isEqualTo("Validation failed: idempotencyKey must not be blank");
    }

    private List<String> statusesOf(Caller customer) {
        return read(get(customer, "/orders"), "$.content[*].status");
    }

    private List<Object> cartOf(Caller customer) {
        return read(get(customer, "/cart"), "$.items");
    }
}
