package com.shopsphere.api.payment;

import java.math.BigDecimal;
import java.util.UUID;

import io.micrometer.observation.annotation.Observed;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.exception.PaymentDeclinedException;
import com.shopsphere.api.exception.ResourceNotFoundException;

@Service
@Transactional
public class PaymentService {

    private static final Logger log = LoggerFactory.getLogger(PaymentService.class);

    private final PaymentRepository payments;
    private final PaymentGateway gateway;

    public PaymentService(PaymentRepository payments, PaymentGateway gateway) {
        this.payments = payments;
        this.gateway = gateway;
    }

    @Observed(name = "shopsphere.payment.charge")
    public void charge(UUID orderId, BigDecimal amount, String paymentToken) {
        switch (gateway.charge(amount, paymentToken)) {
            case ChargeResult.Approved(String reference) -> {
                payments.save(new Payment(orderId, amount, reference));
                log.info("Payment captured: orderId={}, amount={}, reference={}", orderId, amount, reference);
            }
            case ChargeResult.Declined(String reason) -> throw new PaymentDeclinedException(reason);
        }
    }

    public void refund(UUID orderId) {
        Payment payment = find(orderId);
        gateway.refund(payment.getReference(), payment.getAmount());
        payment.markRefunded();
    }

    @Transactional(readOnly = true)
    public PaymentResponse forOrder(UUID orderId) {
        return PaymentResponse.from(find(orderId));
    }

    private Payment find(UUID orderId) {
        return payments.findByOrderId(orderId)
                .orElseThrow(() -> new ResourceNotFoundException("Payment for order", orderId));
    }
}
