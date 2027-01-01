package com.shopsphere.common.client;

import java.io.IOException;
import java.time.Duration;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.resilience4j.bulkhead.BulkheadConfig;
import io.github.resilience4j.bulkhead.BulkheadRegistry;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.core.IntervalFunction;
import io.github.resilience4j.micrometer.tagged.TaggedBulkheadMetrics;
import io.github.resilience4j.micrometer.tagged.TaggedCircuitBreakerMetrics;
import io.github.resilience4j.micrometer.tagged.TaggedRetryMetrics;
import io.github.resilience4j.retry.RetryConfig;
import io.github.resilience4j.retry.RetryRegistry;
import io.micrometer.core.instrument.MeterRegistry;
import org.slf4j.MDC;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.http.HttpRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.support.RestClientAdapter;
import org.springframework.web.service.invoker.HttpServiceProxyFactory;

import com.shopsphere.common.error.ApiError;
import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.common.observability.RequestLoggingFilter;

/**
 * Turns an interface with {@code @GetExchange} and {@code @PutExchange} methods into a client for another service
 * (Remote Proxy). Every client finds the instances through service discovery, signs in, and is protected by a
 * {@link ResilienceInterceptor}.
 */
public class ServiceClients {

    private final ObjectProvider<RestClient.Builder> restClients;
    private final ClientHttpRequestFactory connections;
    private final ObjectMapper json;
    private final BulkheadRegistry bulkheads = BulkheadRegistry.of(BulkheadConfig.custom()
            .maxConcurrentCalls(50)
            .maxWaitDuration(Duration.ofMillis(500))
            .build());
    private final CircuitBreakerRegistry breakers = CircuitBreakerRegistry.of(CircuitBreakerConfig.custom()
            .slidingWindowSize(20)
            .minimumNumberOfCalls(10)
            .failureRateThreshold(50)
            .waitDurationInOpenState(Duration.ofSeconds(10))
            .permittedNumberOfCallsInHalfOpenState(3)
            .build());
    private final RetryRegistry retries = RetryRegistry.of(RetryConfig.custom()
            .maxAttempts(3)
            // A random part, so that many clients do not come back at the same moment.
            .intervalFunction(IntervalFunction.ofExponentialRandomBackoff(Duration.ofMillis(100), 2))
            .build());

    ServiceClients(ObjectProvider<RestClient.Builder> restClients, ClientHttpRequestFactory connections,
            ObjectMapper json, MeterRegistry metrics) {
        this.restClients = restClients;
        this.connections = connections;
        this.json = json;
        TaggedBulkheadMetrics.ofBulkheadRegistry(bulkheads).bindTo(metrics);
        TaggedCircuitBreakerMetrics.ofCircuitBreakerRegistry(breakers).bindTo(metrics);
        TaggedRetryMetrics.ofRetryRegistry(retries).bindTo(metrics);
    }

    public <T> T create(String service, Class<T> api) {
        RestClient client = restClients.getObject()
                .baseUrl("http://" + service)
                .requestFactory(connections)
                .requestInterceptor(new ResilienceInterceptor(service, bulkheads.bulkhead(service),
                        breakers.circuitBreaker(service), retries.retry(service)))
                .defaultRequest(request -> request.header(RequestLoggingFilter.REQUEST_ID_HEADER, requestId()))
                .defaultStatusHandler(status -> status.isError(), this::reportError)
                .build();
        return HttpServiceProxyFactory.builderFor(RestClientAdapter.create(client)).build().createClient(api);
    }

    /** Background jobs have no request id. */
    private static String[] requestId() {
        String id = MDC.get(RequestLoggingFilter.MDC_KEY);
        return id == null ? new String[0] : new String[] { id };
    }

    private void reportError(HttpRequest request, ClientHttpResponse response) throws IOException {
        HttpStatus status = HttpStatus.valueOf(response.getStatusCode().value());
        String message = json.readValue(response.getBody(), ApiError.class).message();
        throw switch (status) {
            case PAYMENT_REQUIRED, NOT_FOUND, CONFLICT -> new DownstreamRefusalException(status, message);
            default -> new ServiceUnavailableException(message,
                    new IOException("%s answered %s".formatted(request.getURI(), status)));
        };
    }
}
