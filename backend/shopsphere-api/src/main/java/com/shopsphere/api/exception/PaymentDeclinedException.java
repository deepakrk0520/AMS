package com.shopsphere.api.exception;

/** The payment provider refused the charge (402). */
public final class PaymentDeclinedException extends BusinessException {

    public PaymentDeclinedException(String reason) {
        super("Payment declined: " + reason);
    }
}
