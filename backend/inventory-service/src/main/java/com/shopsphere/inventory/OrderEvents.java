package com.shopsphere.inventory;

import java.util.UUID;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.common.events.EventHandler;

/** An order that will not be delivered gives its stock back, whatever the reason. */
@Configuration
class OrderEvents {

    /** The part of the events from order-service that matters here. */
    record OrderGivenUp(UUID orderId) {
    }

    @Bean
    EventHandler<OrderGivenUp> orderCancelled(Reservations reservations) {
        return new EventHandler<>("order.cancelled", OrderGivenUp.class, order -> reservations.release(order.orderId()));
    }

    @Bean
    EventHandler<OrderGivenUp> checkoutFailed(Reservations reservations) {
        return new EventHandler<>("checkout.failed", OrderGivenUp.class, order -> reservations.release(order.orderId()));
    }
}
