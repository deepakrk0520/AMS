package com.shopsphere.api.fault;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.util.stream.IntStream;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.ActiveProfiles;

import com.shopsphere.api.support.ApiIntegrationTest;

@ActiveProfiles(FaultSimulator.PROFILE)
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
        assertThat(checkout(customer, "key", address, "tok_visa")).hasStatus(500);
        assertThat(stockOf(product)).isEqualTo(5);

        faults.stop(FaultType.PAYMENT_OUTAGE);
        assertThat(checkout(customer, "key", address, "tok_visa")).hasStatus(201);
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
