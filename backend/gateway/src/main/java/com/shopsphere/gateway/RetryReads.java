package com.shopsphere.gateway;

import java.net.http.HttpConnectTimeoutException;
import java.net.http.HttpTimeoutException;

import io.github.resilience4j.core.IntervalFunction;
import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.retry.RetryConfig;
import org.springframework.http.HttpMethod;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.servlet.function.HandlerFilterFunction;
import org.springframework.web.servlet.function.HandlerFunction;
import org.springframework.web.servlet.function.ServerRequest;
import org.springframework.web.servlet.function.ServerResponse;

/**
 * Tries a read up to three times when the connection breaks, for example because an instance has just stopped. An
 * answer is never repeated, even if it is an error, and neither is a service that is too slow: more requests would
 * make it slower. The retry filter of Spring Cloud Gateway MVC only knows answers, not broken connections.
 */
class RetryReads implements HandlerFilterFunction<ServerResponse, ServerResponse> {

    private final Retry retry = Retry.of("reads", RetryConfig.custom()
            .maxAttempts(3)
            .intervalFunction(IntervalFunction.ofExponentialRandomBackoff(50))
            .retryOnException(RetryReads::isBrokenConnection)
            .build());

    @Override
    public ServerResponse filter(ServerRequest request, HandlerFunction<ServerResponse> next) throws Exception {
        if (request.method() != HttpMethod.GET) {
            return next.handle(request);
        }
        return retry.executeCallable(() -> next.handle(request));
    }

    private static boolean isBrokenConnection(Throwable ex) {
        return ex instanceof ResourceAccessException && (ex.getCause() instanceof HttpConnectTimeoutException
                || !(ex.getCause() instanceof HttpTimeoutException));
    }
}
