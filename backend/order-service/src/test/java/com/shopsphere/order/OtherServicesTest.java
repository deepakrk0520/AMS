package com.shopsphere.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Supplier;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.TestPropertySource;
import org.springframework.web.service.annotation.GetExchange;
import org.springframework.web.service.annotation.PostExchange;

import com.shopsphere.common.client.DownstreamRefusalException;
import com.shopsphere.common.client.ServiceClients;
import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.common.test.ServiceTest;

/** Calls over HTTP with ServiceClients: load balancer, token, time limit, retry, circuit breaker. */
@TestPropertySource(properties = { "app.clients.read-timeout=500ms", "app.messaging.queue=shopsphere.other-services" })
class OtherServicesTest extends ServiceTest {

    interface StubClient {

        @GetExchange("/internal/value")
        String value();

        @PostExchange("/internal/value")
        String change();
    }

    private record Answer(int status, String body, int delayMs) {
    }

    private static final Answer OK = new Answer(200, "fine", 0);
    private static final Answer BROKEN = new Answer(500, "{}", 0);
    private static final List<String> CALLS = new CopyOnWriteArrayList<>();
    private static HttpServer first;
    private static HttpServer second;
    private static volatile Supplier<Answer> firstAnswer;

    @Autowired
    private ServiceClients clients;

    @BeforeAll
    static void startTwoInstances() throws IOException {
        first = start("first", () -> firstAnswer.get());
        second = start("second", () -> OK);
    }

    @AfterAll
    static void stopInstances() {
        first.stop(0);
        second.stop(0);
    }

    private static HttpServer start(String name, Supplier<Answer> answer) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        server.createContext("/", exchange -> reply(name, exchange, answer.get()));
        server.start();
        return server;
    }

    private static void reply(String name, HttpExchange exchange, Answer answer) throws IOException {
        CALLS.add(name + " " + exchange.getRequestMethod() + " "
                + exchange.getRequestHeaders().getFirst("Authorization").substring(0, 7));
        pause(answer.delayMs());
        byte[] body = answer.body().getBytes();
        exchange.sendResponseHeaders(answer.status(), body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    private static void pause(int ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
        }
    }

    /** "pair" has two instances, "single" only the first one. */
    @DynamicPropertySource
    static void instances(DynamicPropertyRegistry properties) {
        String instances = "spring.cloud.discovery.client.simple.instances.";
        properties.add(instances + "pair[0].uri", () -> url(first));
        properties.add(instances + "pair[1].uri", () -> url(second));
        for (String single : List.of("refusing", "broken", "posting", "slow")) {
            properties.add(instances + single + "[0].uri", () -> url(first));
        }
    }

    private static String url(HttpServer server) {
        return "http://localhost:" + server.getAddress().getPort();
    }

    @BeforeEach
    void reset() {
        CALLS.clear();
    }

    private StubClient client(String service) {
        return clients.create(service, StubClient.class);
    }

    @Test
    void aBrokenInstanceIsNotNoticedBecauseTheNextTryReachesAnotherOne() {
        firstAnswer = () -> BROKEN;
        StubClient pair = client("pair");
        for (int i = 0; i < 6; i++) {
            assertThat(pair.value()).isEqualTo("fine");
        }
        assertThat(CALLS).contains("first GET Bearer ", "second GET Bearer ");
    }

    @Test
    void aRefusalIsPassedOnAndNotRepeated() {
        firstAnswer = () -> new Answer(409, """
                {"timestamp": "2027-01-01T00:00:00Z", "status": 409, "error": "Conflict",
                 "message": "Only 1 in stock", "path": "/"}""", 0);
        assertThatThrownBy(client("refusing")::value).isInstanceOf(DownstreamRefusalException.class)
                .hasMessage("Only 1 in stock");
        assertThat(CALLS).hasSize(1);
    }

    @Test
    void duringALongOutageTheOtherServiceIsLeftAlone() {
        firstAnswer = () -> BROKEN;
        StubClient broken = client("broken");
        for (int i = 0; i < 15; i++) {
            assertThatThrownBy(broken::value).isInstanceOf(ServiceUnavailableException.class);
        }
        // Ten calls with three tries each. Then the circuit breaker is open.
        assertThat(CALLS).hasSize(30);
    }

    @Test
    void aPostIsNeverRepeated() {
        firstAnswer = () -> BROKEN;
        assertThatThrownBy(client("posting")::change).isInstanceOf(ServiceUnavailableException.class);
        assertThat(CALLS).hasSize(1);
    }

    @Test
    void aSlowServiceIsGivenUp() {
        firstAnswer = () -> new Answer(200, "late", 1_000);
        long start = System.nanoTime();
        assertThatThrownBy(client("slow")::value).isInstanceOf(ServiceUnavailableException.class);
        assertThat((System.nanoTime() - start) / 1_000_000).isBetween(1_400L, 3_000L);
    }

    @Test
    void anUnknownServiceIsUnavailable() {
        assertThatThrownBy(client("missing-" + UUID.randomUUID())::value)
                .isInstanceOf(ServiceUnavailableException.class);
    }
}
