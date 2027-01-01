package com.shopsphere.payment;

import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Returns the money of cancelled orders. The open refunds are in the database, so none gets lost: if the provider
 * does not answer, they are tried again, for as long as it takes.
 */
@Component
class RefundJob {

    private static final Logger log = LoggerFactory.getLogger(RefundJob.class);

    private final PaymentRepository payments;
    private final PaymentGateway gateway;
    private final TransactionTemplate transaction;

    RefundJob(PaymentRepository payments, PaymentGateway gateway, TransactionTemplate transaction) {
        this.payments = payments;
        this.gateway = gateway;
        this.transaction = transaction;
    }

    @Scheduled(fixedDelayString = "${app.payment.refund-interval}")
    void run() {
        try {
            payments.findOpen().forEach(this::giveBack);
        } catch (PaymentUnavailableException ex) {
            // The others would fail as well. They are tried again in a moment.
            log.warn("Refunds have to wait: {}", ex.getMessage());
        }
    }

    private void giveBack(UUID orderId) {
        transaction.executeWithoutResult(status -> payments.lockOpen(orderId).ifPresent(this::giveBack));
    }

    /** The provider recognises a repeated refund, so a crash between the two lines does no harm. */
    private void giveBack(Payment payment) {
        if (payment.getStatus() == PaymentStatus.REFUND_PENDING) {
            gateway.refund(payment.getReference(), payment.getAmount());
            payment.setStatus(PaymentStatus.REFUNDED);
        } else {
            gateway.cancelCharge(payment.getId());
            payment.setStatus(PaymentStatus.CANCELLED);
        }
        log.info("Payment returned: orderId={}, status={}", payment.getId(), payment.getStatus());
    }
}
