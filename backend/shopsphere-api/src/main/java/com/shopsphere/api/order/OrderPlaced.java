package com.shopsphere.api.order;

import java.math.BigDecimal;
import java.util.UUID;

import com.shopsphere.api.messaging.IntegrationEvent;

/** Published when an order has been paid. */
public record OrderPlaced(UUID orderId, BigDecimal total) implements IntegrationEvent {

    @Override
    public String type() {
        return "order.placed";
    }
}
