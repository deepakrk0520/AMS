package com.shopsphere.gateway;

import java.net.URI;
import java.util.Map;

import org.junit.jupiter.api.BeforeEach;
import org.springframework.boot.test.autoconfigure.actuate.observability.AutoConfigureObservability;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.TestPropertySource;
import org.springframework.web.client.RestClient;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.ServiceTest;

/** The gateway with a real port, and small servers in the place of the services. */
@AutoConfigureObservability
@TestPropertySource(properties = "management.otlp.tracing.export.enabled=false")
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
abstract class GatewayTest extends ServiceTest {

    static final StubServices SERVICES = new StubServices();

    /** Errors are normal answers here. */
    private final RestClient http = RestClient.builder().requestFactory(new JdkClientHttpRequestFactory())
            .defaultStatusHandler(HttpStatusCode::isError, (request, response) -> { }).build();

    @LocalServerPort
    private int port;

    /** Instead of asking discovery-service. */
    @DynamicPropertySource
    static void instances(DynamicPropertyRegistry properties) {
        StubServices.NAMES.forEach(name -> properties.add(
                "spring.cloud.discovery.client.simple.instances." + name + "[0].uri", () -> SERVICES.url(name)));
    }

    @BeforeEach
    void resetServices() {
        SERVICES.reset();
    }

    ResponseEntity<String> call(HttpMethod method, String path, Map<String, String> headers) {
        return http.method(method).uri(URI.create("http://localhost:" + port + path))
                .headers(all -> headers.forEach(all::set))
                .retrieve().toEntity(String.class);
    }

    ResponseEntity<String> get(String path) {
        return call(HttpMethod.GET, path, Map.of());
    }

    ResponseEntity<String> getAs(Caller caller, String path) {
        return call(HttpMethod.GET, path, Map.of("Authorization", "Bearer " + caller.token()));
    }
}
