package com.shopsphere.payment;

import java.util.UUID;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.common.security.CustomerId;

/** Customers see the payments of their own orders. The {@code /internal} endpoints are for order-service. */
@RestController
class PaymentController {

    private final PaymentService payments;

    PaymentController(PaymentService payments) {
        this.payments = payments;
    }

    @GetMapping("/api/v1/orders/{orderId}/payment")
    PaymentResponse getOwn(@CustomerId UUID customerId, @PathVariable UUID orderId) {
        return payments.getOwn(customerId, orderId);
    }

    /** PUT with the id of the order, so the request can be repeated after a lost answer. */
    @PutMapping("/internal/payments/{orderId}")
    PaymentResponse charge(@PathVariable UUID orderId, @RequestBody ChargeRequest request) {
        return payments.charge(orderId, request);
    }

    @GetMapping("/internal/payments/{orderId}")
    PaymentResponse get(@PathVariable UUID orderId) {
        return payments.get(orderId);
    }
}
