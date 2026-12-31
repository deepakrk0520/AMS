package com.shopsphere.api.exception;

/** The payment provider did not answer, so nobody knows whether it has taken the money (503). */
public final class PaymentUnavailableException extends BusinessException {

    public PaymentUnavailableException(Throwable cause) {
        super("Payments are not possible right now. Please try again in a few minutes");
        initCause(cause);
    }
}
