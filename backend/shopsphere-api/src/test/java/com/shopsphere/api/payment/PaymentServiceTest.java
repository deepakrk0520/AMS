package com.shopsphere.api.payment;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import java.math.BigDecimal;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.mockito.ArgumentCaptor;

import com.shopsphere.api.exception.PaymentDeclinedException;

/** Payment rules with the simulated provider; needs no database. */
class PaymentServiceTest {

    private static final BigDecimal AMOUNT = new BigDecimal("42.00");

    private final PaymentRepository payments = mock();
    private final PaymentService service = new PaymentService(payments, new SimulatedPaymentGateway());

    @Test
    void approvedChargeIsStoredWithTheProviderReference() {
        service.charge(UUID.randomUUID(), AMOUNT, "tok_visa");

        ArgumentCaptor<Payment> saved = ArgumentCaptor.captor();
        verify(payments).save(saved.capture());
        assertThat(saved.getValue().getStatus()).isEqualTo(PaymentStatus.CAPTURED);
        assertThat(saved.getValue().getAmount()).isEqualTo(AMOUNT);
        assertThat(saved.getValue().getReference()).startsWith("sim_");
    }

    @ParameterizedTest
    @CsvSource({ "tok_declined, card was declined", "tok_insufficient_funds, insufficient funds" })
    void declinedChargeIsNotStored(String token, String reason) {
        assertThatThrownBy(() -> service.charge(UUID.randomUUID(), AMOUNT, token))
                .isInstanceOf(PaymentDeclinedException.class).hasMessage("Payment declined: " + reason);
        verify(payments, never()).save(any());
    }

    @Test
    void refundMarksThePayment() {
        UUID orderId = UUID.randomUUID();
        Payment payment = new Payment(orderId, AMOUNT, "sim_1");
        given(payments.findByOrderId(orderId)).willReturn(Optional.of(payment));

        service.refund(orderId);

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.REFUNDED);
    }
}
