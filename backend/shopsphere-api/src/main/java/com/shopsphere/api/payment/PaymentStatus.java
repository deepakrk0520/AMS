package com.shopsphere.api.payment;

public enum PaymentStatus {
    CAPTURED,
    /** The order was cancelled; the provider still has to return the money. */
    REFUND_PENDING,
    REFUNDED
}
