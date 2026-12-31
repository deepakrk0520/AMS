package com.shopsphere.api.order;

import java.util.UUID;

import com.shopsphere.api.messaging.IntegrationEvent;

/** The order was given up. If the provider did take money without our knowledge, it has to be returned. */
public record OrderPaymentFailed(UUID orderId) implements IntegrationEvent {

    @Override
    public String type() {
        return "order.payment-failed";
    }
}
