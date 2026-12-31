package com.shopsphere.api.observability;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.DistributionSummary;
import io.micrometer.core.instrument.MeterRegistry;

import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

import com.shopsphere.api.order.OrderCancelled;
import com.shopsphere.api.order.OrderPlaced;

/** Counts what matters to the shop. The listeners run after the commit, so a failed checkout never counts. */
@Component
class BusinessMetrics {

    private final DistributionSummary orderValue;
    private final Counter cancelledOrders;

    BusinessMetrics(MeterRegistry registry) {
        orderValue = DistributionSummary.builder("shopsphere.order.value")
                .description("Placed orders and their totals").register(registry);
        cancelledOrders = Counter.builder("shopsphere.orders.cancelled")
                .description("Cancelled orders").register(registry);
    }

    @TransactionalEventListener
    void on(OrderPlaced event) {
        orderValue.record(event.total().doubleValue());
    }

    @TransactionalEventListener
    void on(OrderCancelled event) {
        cancelledOrders.increment();
    }
}
