package com.shopsphere.api.payment;

import java.math.BigDecimal;
import java.util.UUID;
import java.util.function.Supplier;

import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.retry.Retry;

import com.shopsphere.api.exception.PaymentUnavailableException;

/**
 * Protects the shop from a failing payment provider (Decorator). A short disturbance is bridged by
 * trying again. If the failures go on, the circuit breaker opens: requests then fail at once
 * instead of piling up, and the provider gets time to recover.
 */
class ResilientPaymentGateway implements PaymentGateway {

    private final PaymentGateway gateway;
    private final CircuitBreaker breaker;
    private final Retry retry;

    ResilientPaymentGateway(PaymentGateway gateway, CircuitBreaker breaker, Retry retry) {
        this.gateway = gateway;
        this.breaker = breaker;
        this.retry = retry;
    }

    @Override
    public ChargeResult charge(UUID orderId, BigDecimal amount, String paymentToken) {
        return protect(() -> gateway.charge(orderId, amount, paymentToken));
    }

    @Override
    public void refund(String reference, BigDecimal amount) {
        protect(() -> {
            gateway.refund(reference, amount);
            return null;
        });
    }

    @Override
    public void cancelCharge(UUID orderId) {
        protect(() -> {
            gateway.cancelCharge(orderId);
            return null;
        });
    }

    /** The breaker is outside: all tries of one call count as one success or failure. */
    private <T> T protect(Supplier<T> call) {
        try {
            return breaker.executeSupplier(() -> retry.executeSupplier(call));
        } catch (CallNotPermittedException ex) {
            throw new PaymentUnavailableException(ex);
        }
    }
}
