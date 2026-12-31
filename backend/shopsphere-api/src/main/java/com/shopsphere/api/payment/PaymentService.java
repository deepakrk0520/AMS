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
public class PaymentService {

    private static final Logger log = LoggerFactory.getLogger(PaymentService.class);

    private final PaymentRepository payments;
    private final PaymentGateway gateway;

    public PaymentService(PaymentRepository payments, PaymentGateway gateway) {
        this.payments = payments;
        this.gateway = gateway;
    }

    /** Takes the money and returns the provider's reference. No transaction, because the provider may be slow. */
    @Observed(name = "shopsphere.payment.charge")
    public String charge(UUID orderId, BigDecimal amount, String paymentToken) {
        return switch (gateway.charge(orderId, amount, paymentToken)) {
            case ChargeResult.Approved(String reference) -> reference;
            case ChargeResult.Declined(String reason) -> throw new PaymentDeclinedException(reason);
        };
    }

    @Transactional
    public void record(UUID orderId, BigDecimal amount, String reference) {
        payments.save(new Payment(orderId, amount, reference));
        log.info("Payment captured: orderId={}, amount={}, reference={}", orderId, amount, reference);
    }

    /** Only notes the refund. {@link PaymentEventListener} carries it out. */
    @Transactional
    public void requestRefund(UUID orderId) {
        find(orderId).requestRefund();
    }

    /** May be called twice for the same order: the second time there is nothing left to do. */
    @Transactional
    public void refund(UUID orderId) {
        Payment payment = find(orderId);
        if (payment.getStatus() == PaymentStatus.REFUND_PENDING) {
            gateway.refund(payment.getReference(), payment.getAmount());
            payment.markRefunded();
            log.info("Payment refunded: orderId={}, reference={}", orderId, payment.getReference());
        }
    }

    public void cancelCharge(UUID orderId) {
        gateway.cancelCharge(orderId);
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
