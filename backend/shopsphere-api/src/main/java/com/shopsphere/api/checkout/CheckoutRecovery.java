package com.shopsphere.api.checkout;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import com.shopsphere.api.order.OrderRepository;

/**
 * Undoes checkouts that never finished, for example because the API was stopped between the steps. If
 * two instances of the API do this at once, the version of the order lets only one succeed.
 */
@Component
class CheckoutRecovery {

    /** Much longer than any checkout takes. */
    static final Duration GIVE_UP_AFTER = Duration.ofMinutes(5);

    private static final Logger log = LoggerFactory.getLogger(CheckoutRecovery.class);

    private final OrderRepository orders;
    private final CheckoutSteps steps;

    CheckoutRecovery(OrderRepository orders, CheckoutSteps steps) {
        this.orders = orders;
        this.steps = steps;
    }

    @Scheduled(fixedDelayString = "PT1M")
    void run() {
        undoOlderThan(Instant.now().minus(GIVE_UP_AFTER));
    }

    void undoOlderThan(Instant time) {
        for (UUID orderId : orders.findPendingSince(time)) {
            try {
                steps.undo(orderId);
            } catch (RuntimeException ex) {
                // One order must not stop the others. It is tried again in a minute.
                log.error("Checkout could not be undone: orderId={}", orderId, ex);
            }
        }
    }
}
