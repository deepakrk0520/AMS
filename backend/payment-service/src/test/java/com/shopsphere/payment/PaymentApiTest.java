package com.shopsphere.payment;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.willAnswer;
import static org.mockito.Mockito.timeout;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;

import org.junit.jupiter.api.Test;

import com.shopsphere.common.test.Caller;

class PaymentApiTest extends PaymentTest {

    @Test
    void aRepeatedChargeTakesTheMoneyOnce() {
        String first = read(charge("tok_visa"), "$.reference");
        String second = read(charge("tok_visa"), "$.reference");
        assertThat(first).startsWith("sim_").isEqualTo(second);
        verify(provider, times(1)).charge(eq(orderId), any(), any());
    }

    @Test
    void twoChargesAtTheSameTimeAreOnePayment() throws Exception {
        Callable<Integer> call = () -> charge("tok_visa").getResponse().getStatus();
        assertThat(runTogether(List.of(call, call, call))).containsOnly(200);
        assertThat(status()).isEqualTo("CAPTURED");
    }

    @Test
    void aDeclinedCardIsExplainedAndCanBeReplaced() {
        assertError(charge("tok_declined"), 402, "Payment declined: card was declined");
        assertError(charge("tok_insufficient_funds"), 402, "Payment declined: insufficient funds");
        assertThat(charge("tok_visa")).hasStatusOk();
    }

    @Test
    void customersSeeOnlyTheirOwnPayments() {
        charge("tok_visa");
        String path = "/api/v1/orders/" + orderId + "/payment";
        assertThat(get(customer, path)).bodyJson().extractingPath("$.status").isEqualTo("CAPTURED");
        assertThat(get(Caller.customer(), path)).hasStatus(404);
    }

    @Test
    void theMoneyOfACancelledOrderIsReturnedOnce() {
        charge("tok_visa");
        orderCancelled();
        orderCancelled();
        eventually(() -> assertThat(status()).isEqualTo("REFUNDED"));
        String reference = jdbc.sql("select reference from payments where order_id = ?").param(orderId)
                .query(String.class).single();
        verify(provider, timeout(3_000).times(1)).refund(eq(reference), any());
    }

    @Test
    void aChargeThatArrivesAfterTheOrderWasGivenUpIsRefused() {
        checkoutFailed();
        eventually(() -> assertThat(status()).isEqualTo("CANCELLED"));
        assertError(charge("tok_visa"), 409, "The order was given up");
    }

    /** The message that the order was given up is faster than the answer of the provider. */
    @Test
    void aChargeIsUndoneIfTheOrderWasGivenUpInTheMeantime() {
        willAnswer(call -> {
            checkoutFailed();
            eventually(() -> assertThat(status()).isEqualTo("CANCELLED"));
            return new ChargeResult.Approved("sim_late");
        }).given(provider).charge(eq(orderId), any(), any());

        assertError(charge("tok_visa"), 409, "The order was given up");

        eventually(() -> assertThat(status()).isEqualTo("CANCELLED"));
        verify(provider, timeout(5_000).times(2)).cancelCharge(orderId);
    }

    @Test
    void unknownPaymentIsNotFound() {
        assertThat(get(Caller.service(), "/internal/payments/" + UUID.randomUUID())).hasStatus(404);
    }
}
