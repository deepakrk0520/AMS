package com.shopsphere.gateway;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.cloud.client.circuitbreaker.CircuitBreakerFactory;
import org.springframework.cloud.client.loadbalancer.LoadBalancerClient;
import org.springframework.cloud.client.loadbalancer.LoadBalancerInterceptor;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.servlet.function.ServerRequest;
import org.springframework.web.servlet.function.ServerResponse;

/**
 * Collects the order and its payment from two services (API Composition), so the web shop needs only one request for
 * the page. If payment-service is down, the page still shows the order, without the payment.
 */
@Component
class OrderDetailsHandler {

    record OrderDetails(JsonNode order, JsonNode payment) {
    }

    private final RestClient client;
    private final CircuitBreakerFactory<?, ?> breakers;

    OrderDetailsHandler(RestClient.Builder builder, LoadBalancerClient loadBalancer,
            CircuitBreakerFactory<?, ?> breakers) {
        this.client = builder.requestInterceptor(new LoadBalancerInterceptor(loadBalancer)).build();
        this.breakers = breakers;
    }

    ServerResponse get(ServerRequest request) {
        String path = "/api/v1/orders/" + request.pathVariable("id");
        try {
            JsonNode order = read("http://order-service" + path, request);
            JsonNode payment = breakers.create("payment-service")
                    .run(() -> read("http://payment-service" + path + "/payment", request), error -> null);
            return ServerResponse.ok().body(new OrderDetails(order, payment));
        } catch (RestClientResponseException ex) {
            // For example 404: the same answer as from order-service itself.
            return ServerResponse.status(ex.getStatusCode()).contentType(MediaType.APPLICATION_JSON)
                    .body(ex.getResponseBodyAsByteArray());
        }
    }

    /** In the name of the customer, so each service checks that the order belongs to them. */
    private JsonNode read(String url, ServerRequest request) {
        return client.get().uri(url)
                .header(HttpHeaders.AUTHORIZATION, request.headers().firstHeader(HttpHeaders.AUTHORIZATION))
                .retrieve().body(JsonNode.class);
    }
}
