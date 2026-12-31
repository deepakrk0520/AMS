package com.shopsphere.api.payment;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.UUID;

import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.retry.RetryConfig;

import org.junit.jupiter.api.Test;

import com.shopsphere.api.exception.PaymentUnavailableException;

class ResilientPaymentGatewayTest {

    private static final ChargeResult APPROVED = new ChargeResult.Approved("ref");
    private static final PaymentUnavailableException DOWN = new PaymentUnavailableException(null);

    private final PaymentGateway provider = mock();
    private final PaymentGateway gateway = new ResilientPaymentGateway(provider,
            CircuitBreaker.of("test", CircuitBreakerConfig.custom().slidingWindowSize(2).minimumNumberOfCalls(2).build()),
            Retry.of("test", RetryConfig.custom().maxAttempts(3).waitDuration(Duration.ofMillis(1)).build()));

    @Test
    void aShortDisturbanceIsNotNoticed() {
        given(provider.charge(any(), any(), any())).willThrow(DOWN).willThrow(DOWN).willReturn(APPROVED);
        assertThat(charge()).isEqualTo(APPROVED);
    }

    @Test
    void duringALongOutageTheProviderIsLeftAlone() {
        given(provider.charge(any(), any(), any())).willThrow(DOWN);
        for (int i = 0; i < 5; i++) {
            assertThatThrownBy(this::charge).isInstanceOf(PaymentUnavailableException.class);
        }
        // Two calls with three tries each. Then the circuit breaker is open.
        verify(provider, times(6)).charge(any(), any(), any());
    }

    private ChargeResult charge() {
        return gateway.charge(UUID.randomUUID(), BigDecimal.TEN, "tok_visa");
    }
}
