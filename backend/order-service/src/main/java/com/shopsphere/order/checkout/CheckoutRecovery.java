package com.shopsphere.order.checkout;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import com.shopsphere.common.client.DownstreamRefusalException;
import com.shopsphere.order.client.PaymentClient;

/**
 * Ends checkouts that were interrupted, for example because this service was stopped between two steps. If the
 * customer has paid, it goes forward and completes the order. Otherwise it goes back and undoes everything.
 */
@Component
class CheckoutRecovery {

    /** Much longer than any checkout takes. */
    static final Duration GIVE_UP_AFTER = Duration.ofMinutes(5);

    private static final Logger log = LoggerFactory.getLogger(CheckoutRecovery.class);

    private final CheckoutSteps steps;
    private final PaymentClient payments;

    CheckoutRecovery(CheckoutSteps steps, PaymentClient payments) {
        this.steps = steps;
        this.payments = payments;
    }

    @Scheduled(fixedDelayString = "PT1M")
    void run() {
        finishOlderThan(Instant.now().minus(GIVE_UP_AFTER));
    }

    void finishOlderThan(Instant time) {
        for (UUID orderId : steps.findStartedBefore(time)) {
            try {
                finish(orderId);
            } catch (RuntimeException ex) {
                // One checkout must not stop the others. It is tried again in a minute.
                log.error("Checkout could not be finished: orderId={}", orderId, ex);
            }
        }
    }

    private void finish(UUID orderId) {
        if (isPaid(orderId)) {
            steps.complete(orderId);
        } else {
            steps.undo(orderId);
        }
    }

    private boolean isPaid(UUID orderId) {
        try {
            return payments.get(orderId).status().equals("CAPTURED");
        } catch (DownstreamRefusalException ex) {
            return false; // payment-service knows no payment for this order
        }
    }
}
