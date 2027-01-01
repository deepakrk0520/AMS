package com.shopsphere.order.order;

import java.util.UUID;

import com.shopsphere.common.events.IntegrationEvent;

/**
 * Published when a paid order has been cancelled. inventory-service takes the items back and payment-service returns
 * the money. Nobody leads this (choreography), because neither can refuse and the order does not matter.
 */
public record OrderCancelled(UUID orderId) implements IntegrationEvent {

    @Override
    public String type() {
        return "order.cancelled";
    }
}
