package com.shopsphere.order.client;

import java.math.BigDecimal;
import java.util.UUID;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.service.annotation.GetExchange;
import org.springframework.web.service.annotation.PutExchange;

public interface PaymentClient {

    record Charge(UUID customerId, BigDecimal amount, String paymentToken) {

        /** Without the token, in case somebody logs it. */
        @Override
        public String toString() {
            return "Charge[amount=" + amount + "]";
        }
    }

    record Payment(String status) {
    }

    @PutExchange("/internal/payments/{orderId}")
    Payment charge(@PathVariable UUID orderId, @RequestBody Charge charge);

    @GetExchange("/internal/payments/{orderId}")
    Payment get(@PathVariable UUID orderId);
}
