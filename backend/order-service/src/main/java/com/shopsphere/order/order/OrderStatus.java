package com.shopsphere.order.order;

import java.util.Set;

/**
 * The life of an order as a state machine:
 *
 * <pre>
 * PENDING --> PAID --> SHIPPED --> DELIVERED
 *    |          |
 *    v          v
 * PAYMENT_   CANCELLED
 * FAILED
 * </pre>
 */
public enum OrderStatus {
    PENDING,
    PAID,
    PAYMENT_FAILED,
    SHIPPED,
    DELIVERED,
    CANCELLED;

    /** Only the checkout knows whether an order was paid, so nobody can set these by hand. */
    public static final Set<OrderStatus> SET_BY_CHECKOUT = Set.of(PENDING, PAID, PAYMENT_FAILED);

    public boolean canBecome(OrderStatus next) {
        return switch (this) {
            case PENDING -> next == PAID || next == PAYMENT_FAILED;
            case PAID -> next == SHIPPED || next == CANCELLED;
            case SHIPPED -> next == DELIVERED;
            case PAYMENT_FAILED, DELIVERED, CANCELLED -> false;
        };
    }
}
