package com.shopsphere.api.payment;

import java.math.BigDecimal;

/** Boundary to the payment provider. A real provider replaces {@link SimulatedPaymentGateway} here. */
public interface PaymentGateway {

    ChargeResult charge(BigDecimal amount, String paymentToken);

    void refund(String reference, BigDecimal amount);
}
