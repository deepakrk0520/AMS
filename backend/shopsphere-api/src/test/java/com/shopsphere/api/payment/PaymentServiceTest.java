package com.shopsphere.api.payment;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import java.math.BigDecimal;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import com.shopsphere.api.exception.PaymentDeclinedException;

/** Payment rules; needs no database. */
class PaymentServiceTest {

    private static final BigDecimal AMOUNT = new BigDecimal("42.00");
    private static final UUID ORDER_ID = UUID.randomUUID();

    private final PaymentRepository payments = mock();

    @Test
    void approvedChargeReturnsTheProviderReference() {
        assertThat(simulated().charge(ORDER_ID, AMOUNT, "tok_visa")).startsWith("sim_");
    }

    @ParameterizedTest
    @CsvSource({ "tok_declined, card was declined", "tok_insufficient_funds, insufficient funds" })
    void declinedChargeIsAnError(String token, String reason) {
        assertThatThrownBy(() -> simulated().charge(ORDER_ID, AMOUNT, token))
                .isInstanceOf(PaymentDeclinedException.class).hasMessage("Payment declined: " + reason);
    }

    @Test
    void aRepeatedRefundMessageReturnsTheMoneyOnce() {
        PaymentGateway gateway = mock();
        PaymentService service = new PaymentService(payments, gateway);
        Payment payment = new Payment(ORDER_ID, AMOUNT, "sim_1");
        given(payments.findByOrderId(ORDER_ID)).willReturn(Optional.of(payment));

        service.requestRefund(ORDER_ID);
        service.refund(ORDER_ID);
        service.refund(ORDER_ID);

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.REFUNDED);
        verify(gateway, times(1)).refund("sim_1", AMOUNT);
    }

    private PaymentService simulated() {
        return new PaymentService(payments, new SimulatedPaymentGateway());
    }
}
