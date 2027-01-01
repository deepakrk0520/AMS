package com.shopsphere.payment;

import org.springframework.http.HttpStatus;

import com.shopsphere.common.error.BusinessException;

/** The payment provider refused the charge (402). */
public class PaymentDeclinedException extends BusinessException {

    public PaymentDeclinedException(String reason) {
        super(HttpStatus.PAYMENT_REQUIRED, "Payment declined: " + reason);
    }
}
