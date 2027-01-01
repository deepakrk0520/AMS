package com.shopsphere.payment;

import java.math.BigDecimal;
import java.util.UUID;

import io.micrometer.observation.annotation.Observed;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.common.error.ResourceNotFoundException;

/** Takes money for orders. Giving it back is only noted here; {@link RefundJob} carries it out. */
@Service
public class PaymentService {

    private static final Logger log = LoggerFactory.getLogger(PaymentService.class);

    private final PaymentRepository payments;
    private final PaymentGateway gateway;

    PaymentService(PaymentRepository payments, PaymentGateway gateway) {
        this.payments = payments;
        this.gateway = gateway;
    }

    /**
     * Can be repeated: the second time it returns the same payment. No transaction around the call of the provider,
     * because a slow provider must not block database connections.
     */
    @Observed(name = "shopsphere.payment.charge")
    public PaymentResponse charge(UUID orderId, ChargeRequest request) {
        return payments.findById(orderId).map(PaymentService::alreadyKnown)
                .orElseGet(() -> chargeNow(orderId, request));
    }

    private static PaymentResponse alreadyKnown(Payment payment) {
        if (payment.getStatus() != PaymentStatus.CAPTURED) {
            throw new ConflictException("The order was given up");
        }
        return PaymentResponse.from(payment);
    }

    private PaymentResponse chargeNow(UUID orderId, ChargeRequest request) {
        BigDecimal amount = request.amount();
        return switch (gateway.charge(orderId, amount, request.paymentToken())) {
            case ChargeResult.Approved(String reference) -> {
                log.info("Payment captured: orderId={}, amount={}, reference={}", orderId, amount, reference);
                yield save(Payment.captured(orderId, request.customerId(), amount, reference));
            }
            case ChargeResult.Declined(String reason) -> throw new PaymentDeclinedException(reason);
        };
    }

    /** Saving fails if somebody was faster: the same request a second time, or the message that the order was given up. */
    private PaymentResponse save(Payment payment) {
        try {
            return PaymentResponse.from(payments.save(payment));
        } catch (DataIntegrityViolationException ex) {
            Payment first = payments.findById(payment.getId()).orElseThrow();
            if (first.getStatus() == PaymentStatus.CANCELLED) {
                // That was too early: the provider has taken the money only now.
                first.setStatus(PaymentStatus.CANCEL_PENDING);
                payments.save(first);
            }
            return alreadyKnown(first);
        }
    }

    /** The order was cancelled, or its checkout failed. Perhaps nothing was paid yet. */
    @Transactional
    public void giveBack(UUID orderId) {
        payments.findById(orderId).ifPresentOrElse(
                Payment::requestRefund,
                () -> payments.save(Payment.givenUp(orderId)));
    }

    /** For order-service, when it has lost the answer to a charge. */
    @Transactional(readOnly = true)
    public PaymentResponse get(UUID orderId) {
        return payments.findById(orderId).map(PaymentResponse::from).orElseThrow(() -> notFound(orderId));
    }

    @Transactional(readOnly = true)
    public PaymentResponse getOwn(UUID customerId, UUID orderId) {
        return payments.findByOrderIdAndCustomerId(orderId, customerId).map(PaymentResponse::from)
                .orElseThrow(() -> notFound(orderId));
    }

    private static ResourceNotFoundException notFound(UUID orderId) {
        return new ResourceNotFoundException("Payment for order", orderId);
    }
}
