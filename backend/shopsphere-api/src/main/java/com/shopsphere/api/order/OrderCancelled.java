package com.shopsphere.api.order;

import java.util.UUID;

import com.shopsphere.api.messaging.IntegrationEvent;

/** Published when a paid order has been cancelled. The customer gets the money back. */
public record OrderCancelled(UUID orderId) implements IntegrationEvent {

    @Override
    public String type() {
        return "order.cancelled";
    }
}
