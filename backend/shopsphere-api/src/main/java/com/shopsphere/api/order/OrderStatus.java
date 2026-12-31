package com.shopsphere.api.order;

/** PAID to SHIPPED to DELIVERED; an order can be cancelled only before it ships. */
public enum OrderStatus {
    PAID,
    SHIPPED,
    DELIVERED,
    CANCELLED;

    public boolean canBecome(OrderStatus next) {
        return switch (this) {
            case PAID -> next == SHIPPED || next == CANCELLED;
            case SHIPPED -> next == DELIVERED;
            case DELIVERED, CANCELLED -> false;
        };
    }
}
