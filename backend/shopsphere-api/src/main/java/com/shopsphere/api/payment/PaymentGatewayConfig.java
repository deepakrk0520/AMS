package com.shopsphere.api.payment;

import java.time.Duration;

import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.core.IntervalFunction;
import io.github.resilience4j.micrometer.tagged.TaggedCircuitBreakerMetrics;
import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.retry.RetryConfig;
import io.micrometer.core.instrument.MeterRegistry;

import org.springframework.beans.factory.ObjectProvider;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.api.exception.PaymentUnavailableException;

/** Puts the gateway together. A real provider replaces {@link SimulatedPaymentGateway} here. */
@Configuration
class PaymentGatewayConfig {

    @Bean
    PaymentGateway paymentGateway(ObjectProvider<PaymentGatewayWrapper> wrappers, MeterRegistry metrics) {
        PaymentGateway provider = new SimulatedPaymentGateway();
        for (PaymentGatewayWrapper wrapper : wrappers) {
            provider = wrapper.apply(provider);
        }
        return new ResilientPaymentGateway(provider, circuitBreaker(metrics), retry());
    }

    private static CircuitBreaker circuitBreaker(MeterRegistry metrics) {
        CircuitBreakerRegistry registry = CircuitBreakerRegistry.of(CircuitBreakerConfig.custom()
                .slidingWindowSize(20)
                .minimumNumberOfCalls(10)
                .failureRateThreshold(50)
                .waitDurationInOpenState(Duration.ofSeconds(10))
                .permittedNumberOfCallsInHalfOpenState(3)
                .recordExceptions(PaymentUnavailableException.class)
                .build());
        TaggedCircuitBreakerMetrics.ofCircuitBreakerRegistry(registry).bindTo(metrics);
        return registry.circuitBreaker("payment");
    }

    private static Retry retry() {
        return Retry.of("payment", RetryConfig.custom()
                .maxAttempts(3)
                .intervalFunction(IntervalFunction.ofExponentialRandomBackoff(Duration.ofMillis(100), 2))
                .retryExceptions(PaymentUnavailableException.class)
                .build());
    }
}
