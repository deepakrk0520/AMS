package com.shopsphere.payment;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record PaymentResponse(UUID orderId, BigDecimal amount, PaymentStatus status, String reference,
        Instant createdAt) {

    public static PaymentResponse from(Payment payment) {
        return new PaymentResponse(payment.getId(), payment.getAmount(), payment.getStatus(),
                payment.getReference(), payment.getCreatedAt());
    }
}
