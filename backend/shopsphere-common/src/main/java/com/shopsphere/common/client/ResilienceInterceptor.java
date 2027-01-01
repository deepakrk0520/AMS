package com.shopsphere.common.client;

import java.io.IOException;
import java.util.concurrent.Callable;

import io.github.resilience4j.bulkhead.Bulkhead;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.retry.Retry;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.ClientHttpRequestExecution;
import org.springframework.http.client.ClientHttpRequestInterceptor;
import org.springframework.http.client.ClientHttpResponse;

import com.shopsphere.common.error.ServiceUnavailableException;

/**
 * Protects this service from a slow or broken other service. From the outside to the inside:
 *
 * <ol>
 * <li>Bulkhead: only so many calls at the same time, so that one slow service cannot take all our threads.
 * <li>Circuit breaker: after too many failures the calls fail at once, and the other service can recover.
 * <li>Retry: bridges a short disturbance. The load balancer is called again for each try, so the next try
 * normally reaches another instance.
 * </ol>
 */
class ResilienceInterceptor implements ClientHttpRequestInterceptor {

    private final String service;
    private final Bulkhead bulkhead;
    private final CircuitBreaker breaker;
    private final Retry retry;

    ResilienceInterceptor(String service, Bulkhead bulkhead, CircuitBreaker breaker, Retry retry) {
        this.service = service;
        this.bulkhead = bulkhead;
        this.breaker = breaker;
        this.retry = retry;
    }

    @Override
    public ClientHttpResponse intercept(HttpRequest request, byte[] body, ClientHttpRequestExecution execution) {
        Callable<ClientHttpResponse> call = () -> failOnServerError(execution.execute(request, body));
        // A POST may not be repeated, because nobody knows whether the first try has worked.
        Callable<ClientHttpResponse> repeated = request.getMethod() == HttpMethod.POST
                ? call : Retry.decorateCallable(retry, call);
        try {
            return bulkhead.executeCallable(CircuitBreaker.decorateCallable(breaker, repeated));
        } catch (Exception ex) {
            throw new ServiceUnavailableException("This is not possible right now. Please try again in a few minutes",
                    new IOException("%s: %s".formatted(service, ex.getMessage()), ex));
        }
    }

    /** 503 is a proper answer: the other service works, but something that it needs does not. */
    private static ClientHttpResponse failOnServerError(ClientHttpResponse response) throws IOException {
        if (response.getStatusCode().is5xxServerError()
                && response.getStatusCode() != HttpStatus.SERVICE_UNAVAILABLE) {
            response.close();
            throw new IOException("answered " + response.getStatusCode());
        }
        return response;
    }
}
