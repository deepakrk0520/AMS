package com.shopsphere.payment;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import com.shopsphere.common.test.Caller;

/** The payment provider does not answer. */
class PaymentOutageTest extends PaymentTest {

    private static final String OUTAGE = "/api/v1/admin/faults/PAYMENT_OUTAGE";

    private void startOutage() {
        assertThat(put(Caller.admin(), OUTAGE + "?seconds=60", "")).hasStatusOk();
    }

    @AfterEach
    void stopOutage() {
        assertThat(delete(Caller.admin(), OUTAGE)).hasStatusOk();
    }

    @Test
    void aChargeFailsAndCanBeRepeatedLater() {
        startOutage();
        assertThat(charge("tok_visa")).hasStatus(503);
        stopOutage();
        assertThat(charge("tok_visa")).hasStatusOk();
    }

    @Test
    void aRefundWaitsUntilTheProviderIsBack() throws InterruptedException {
        charge("tok_visa");
        startOutage();
        orderCancelled();
        eventually(() -> assertThat(status()).isEqualTo("REFUND_PENDING"));
        Thread.sleep(2_000); // the refund job has tried several times
        assertThat(status()).isEqualTo("REFUND_PENDING");

        stopOutage();
        eventually(() -> assertThat(status()).isEqualTo("REFUNDED"));
    }
}
