package com.shopsphere.payment;

import com.shopsphere.common.error.ServiceUnavailableException;

/** The payment provider did not answer, so nobody knows whether it has taken the money (503). */
public class PaymentUnavailableException extends ServiceUnavailableException {

    public PaymentUnavailableException(Throwable cause) {
        super("Payments are not possible right now. Please try again in a few minutes", cause);
    }
}
