package com.shopsphere.payment;

import java.util.UUID;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.common.events.EventHandler;

/** An order that will not be delivered gives its money back, whatever the reason. */
@Configuration
class OrderEvents {

    /** The part of the events from order-service that matters here. */
    record OrderGivenUp(UUID orderId) {
    }

    @Bean
    EventHandler<OrderGivenUp> orderCancelled(PaymentService payments) {
        return new EventHandler<>("order.cancelled", OrderGivenUp.class, order -> payments.giveBack(order.orderId()));
    }

    @Bean
    EventHandler<OrderGivenUp> checkoutFailed(PaymentService payments) {
        return new EventHandler<>("checkout.failed", OrderGivenUp.class, order -> payments.giveBack(order.orderId()));
    }
}
