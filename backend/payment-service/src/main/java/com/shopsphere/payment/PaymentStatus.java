package com.shopsphere.payment;

/**
 * The life of a payment:
 *
 * <pre>
 * CAPTURED --> REFUND_PENDING --> REFUNDED
 *
 * CANCEL_PENDING --> CANCELLED
 * </pre>
 *
 * The second row is for an order that was given up before this service knew about a payment. Perhaps the provider
 * has taken the money all the same, for example when its answer got lost.
 */
public enum PaymentStatus {

    CAPTURED,
    /** The order was cancelled; the provider still has to return the money. */
    REFUND_PENDING,
    REFUNDED,
    /** The provider still has to undo the charge, if there was one. */
    CANCEL_PENDING,
    CANCELLED
}
