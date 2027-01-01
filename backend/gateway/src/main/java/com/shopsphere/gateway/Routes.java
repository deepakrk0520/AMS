package com.shopsphere.gateway;

import static org.springframework.cloud.gateway.server.mvc.filter.AfterFilterFunctions.removeResponseHeader;
import static org.springframework.cloud.gateway.server.mvc.filter.BeforeFilterFunctions.rewritePath;
import static org.springframework.cloud.gateway.server.mvc.filter.CircuitBreakerFilterFunctions.circuitBreaker;
import static org.springframework.cloud.gateway.server.mvc.filter.LoadBalancerFilterFunctions.lb;
import static org.springframework.cloud.gateway.server.mvc.handler.GatewayRouterFunctions.route;
import static org.springframework.cloud.gateway.server.mvc.handler.HandlerFunctions.http;
import static org.springframework.web.servlet.function.RequestPredicates.path;

import java.util.Arrays;
import java.util.Map;

import org.slf4j.MDC;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.function.RequestPredicate;
import org.springframework.web.servlet.function.RouterFunction;
import org.springframework.web.servlet.function.ServerRequest;
import org.springframework.web.servlet.function.ServerResponse;

import com.shopsphere.common.observability.RequestLoggingFilter;

/**
 * Which service answers which path (API Gateway). The first match counts, so special paths come before general ones.
 * There is no route to {@code /internal} and {@code /oauth2}: from outside, they do not exist.
 */
@Configuration
class Routes {

    private static final String REQUEST_ID = RequestLoggingFilter.REQUEST_ID_HEADER;

    @Bean
    RouterFunction<ServerResponse> shop(OrderDetailsHandler orderDetails) {
        return route()
                .GET("/api/v1/health", request -> ServerResponse.ok().body(Map.of("status", "UP")))
                .GET("/api/v1/orders/{id}/details", orderDetails::get)
                .build()
                .and(service("payment-service", "/api/v1/orders/*/payment"))
                .and(service("order-service", "/api/v1/orders/**", "/api/v1/checkout", "/api/v1/admin/orders/**"))
                .and(service("inventory-service", "/api/v1/products/*/availability", "/api/v1/admin/inventory/**"))
                .and(service("catalog-service", "/api/v1/products/**", "/api/v1/categories",
                        "/api/v1/admin/products/**", "/api/v1/admin/categories/**"))
                .and(service("cart-service", "/api/v1/cart/**"))
                .and(service("identity-service", "/api/v1/auth/**", "/api/v1/customers/**",
                        "/api/v1/admin/customers/**"));
    }

    /**
     * From the outside to the inside: the circuit breaker, the retry, the load balancer. So every try can reach
     * another instance, and all tries together count as one call for the circuit breaker.
     */
    private static RouterFunction<ServerResponse> service(String name, String... paths) {
        String faults = "/api/v1/admin/faults/" + name;
        return route(name)
                .route(anyOf(paths).or(path(faults + "/**")), http())
                .before(rewritePath(faults + "(?<rest>.*)", "/api/v1/admin/faults${rest}"))
                .before(Routes::passRequestIdOn)
                .filter(circuitBreaker(breaker -> breaker.setId(name).setFallbackPath("/unavailable")))
                .filter(new RetryReads())
                .filter(lb(name))
                .after(removeResponseHeader(REQUEST_ID)) // the gateway adds its own
                .build();
    }

    private static RequestPredicate anyOf(String... paths) {
        return Arrays.stream(paths).<RequestPredicate>map(pattern -> path(pattern))
                .reduce(RequestPredicate::or).orElseThrow();
    }

    private static ServerRequest passRequestIdOn(ServerRequest request) {
        return ServerRequest.from(request)
                .headers(headers -> headers.set(REQUEST_ID, MDC.get(RequestLoggingFilter.MDC_KEY))).build();
    }
}
