package com.shopsphere.api.payment;

import java.util.UUID;

import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.amqp.support.AmqpHeaders;
import org.springframework.messaging.handler.annotation.Header;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.stereotype.Component;

/**
 * Returns money after an order was cancelled or its payment failed. If the provider does not answer,
 * the message is tried again later, for as long as it takes.
 */
@Component
class PaymentEventListener {

    /** The part of the events that matters here. Other fields are ignored. */
    record OrderEvent(UUID orderId) {
    }

    private final PaymentService payments;

    PaymentEventListener(PaymentService payments) {
        this.payments = payments;
    }

    @RabbitListener(queues = "${app.messaging.payment-queue}")
    void on(@Payload OrderEvent event, @Header(AmqpHeaders.TYPE) String type) {
        switch (type) {
            case "order.cancelled" -> payments.refund(event.orderId());
            case "order.payment-failed" -> payments.cancelCharge(event.orderId());
            default -> throw new IllegalArgumentException("Unexpected event " + type);
        }
    }
}
