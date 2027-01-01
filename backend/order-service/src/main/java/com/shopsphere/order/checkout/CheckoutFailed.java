package com.shopsphere.order.checkout;

import java.util.UUID;

import com.shopsphere.common.events.IntegrationEvent;

/**
 * The compensation of the saga: inventory-service gives back the reserved stock, and payment-service returns the
 * money, if any was taken. Both also accept it when they have never heard of the order.
 */
record CheckoutFailed(UUID orderId) implements IntegrationEvent {

    @Override
    public String type() {
        return "checkout.failed";
    }
}
