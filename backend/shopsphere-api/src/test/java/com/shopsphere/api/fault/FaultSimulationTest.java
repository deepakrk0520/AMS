package com.shopsphere.api.fault;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

import java.time.Duration;
import java.util.stream.IntStream;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.TestPropertySource;

import com.shopsphere.api.support.ApiIntegrationTest;

/**
 * Has its own schema and queues, because the other test contexts would
 * send its events and handle them without any fault.
 */
@ActiveProfiles(FaultSimulator.PROFILE)
@TestPropertySource(properties = {
        "spring.datasource.hikari.schema=api_test_faults",
        "spring.flyway.default-schema=api_test_faults",
        "spring.jpa.properties.hibernate.default_schema=api_test_faults",
        "app.messaging.exchange=api-test-faults.events",
        "app.messaging.payment-queue=api-test-faults.payments" })
class FaultSimulationTest extends ApiIntegrationTest {

    @Autowired
    private FaultSimulator faults;

    @AfterEach
    void stopFaults() {
        for (FaultType type : FaultType.values()) {
            faults.stop(type);
        }
    }

    @Test
    void errorsMakeSomeRequestsFailUntilStopped() {
        Caller admin = newAdmin();
        assertThat(put(admin, "/admin/faults/ERRORS?seconds=60", "")).hasStatusOk()
                .bodyJson().hasPath("$.ERRORS");
        assertThat(failuresIn(40)).isBetween(1L, 39L);

        assertThat(delete(admin, "/admin/faults/ERRORS")).hasStatusOk();
        assertThat(failuresIn(40)).isZero();
    }

    @Test
    void latencyAndSlowDatabaseDelayRequests() {
        faults.start(FaultType.LATENCY, Duration.ofSeconds(60));
        faults.start(FaultType.SLOW_DATABASE, Duration.ofSeconds(60));
        long start = System.nanoTime();
        assertThat(mvc.get().uri("/api/v1/categories")).hasStatusOk();
        assertThat(Duration.ofNanos(System.nanoTime() - start)).isGreaterThan(Duration.ofSeconds(3));
    }

    @Test
    void paymentOutageFailsCheckoutAndKeepsStockAndCart() {
        String product = newProduct(newAdmin(), "Lamp", "10.00", 5);
        Caller customer = newCustomer();
        addToCart(customer, product, 2);
        String address = newAddress(customer);

        faults.start(FaultType.PAYMENT_OUTAGE, Duration.ofSeconds(60));
        assertThat(checkout(customer, "key", address, "tok_visa")).hasStatus(503);
        assertThat(stockOf(product)).isEqualTo(5);

        faults.stop(FaultType.PAYMENT_OUTAGE);
        assertThat(checkout(customer, "key", address, "tok_visa")).hasStatus(201);
    }

    @Test
    void aRefundWaitsUntilTheProviderIsBack() throws InterruptedException {
        Caller customer = newCustomer();
        String orderId = newOrder(customer, newProduct(newAdmin(), "Lamp", "10.00", 5), 1);

        faults.start(FaultType.PAYMENT_OUTAGE, Duration.ofSeconds(60));
        assertThat(post(customer, "/orders/" + orderId + "/cancel", "")).hasStatusOk();
        Thread.sleep(6_000); // enough for the first tries to fail
        assertThat(paymentOf(customer, orderId)).isEqualTo("REFUND_PENDING");

        faults.stop(FaultType.PAYMENT_OUTAGE);
        await().atMost(Duration.ofSeconds(40))
                .untilAsserted(() -> assertThat(paymentOf(customer, orderId)).isEqualTo("REFUNDED"));
    }

    private String paymentOf(Caller customer, String orderId) {
        return read(get(customer, "/orders/" + orderId + "/payment"), "$.status");
    }

    @Test
    void faultsEndByThemselves() throws InterruptedException {
        faults.start(FaultType.ERRORS, Duration.ofMillis(20));
        Thread.sleep(30);
        assertThat(faults.active()).isEmpty();
    }

    @Test
    void onlyAdminsMayStartFaults() {
        assertThat(put(newCustomer(), "/admin/faults/ERRORS", "")).hasStatus(403);
        assertThat(put(newAdmin(), "/admin/faults/ERRORS?seconds=0", "")).hasStatus(400);
        assertThat(put(newAdmin(), "/admin/faults/UNKNOWN", "")).hasStatus(400);
    }

    private long failuresIn(int requests) {
        return IntStream.range(0, requests)
                .filter(i -> mvc.get().uri("/api/v1/categories").exchange().getResponse().getStatus() == 500)
                .count();
    }
}
