package com.shopsphere.gateway;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.locks.LockSupport;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

/** A small server for each service. It remembers the requests and gives the answer that a test wants. */
final class StubServices {

    static final List<String> NAMES = List.of("identity-service", "catalog-service", "inventory-service",
            "cart-service", "order-service", "payment-service");

    record Received(String service, String method, String path, Map<String, List<String>> headers) {

        String header(String name) {
            return headers.entrySet().stream().filter(entry -> entry.getKey().equalsIgnoreCase(name))
                    .map(entry -> entry.getValue().getFirst()).findFirst().orElse(null);
        }
    }

    record Answer(int status, String body) {
    }

    /** The service breaks the connection without an answer. */
    static final Answer NONE = new Answer(0, "");
    /** The service needs 700 milliseconds. */
    static final Answer SLOW = new Answer(200, "{}");

    final List<Received> received = new CopyOnWriteArrayList<>();
    final Map<String, Answer> answers = new ConcurrentHashMap<>();
    private final Map<String, HttpServer> servers = new ConcurrentHashMap<>();

    StubServices() {
        NAMES.forEach(name -> servers.put(name, start(name)));
    }

    private HttpServer start(String name) {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
            server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
            server.createContext("/", exchange -> answer(name, exchange));
            server.start();
            return server;
        } catch (IOException ex) {
            throw new IllegalStateException(ex);
        }
    }

    private void answer(String name, HttpExchange exchange) throws IOException {
        received.add(new Received(name, exchange.getRequestMethod(), exchange.getRequestURI().toString(),
                Map.copyOf(exchange.getRequestHeaders())));
        Answer answer = answers.getOrDefault(name, new Answer(200, "{\"from\": \"" + name + "\"}"));
        if (answer == NONE) {
            exchange.close();
            return;
        }
        if (answer == SLOW) {
            LockSupport.parkNanos(Duration.ofMillis(700).toNanos());
        }
        byte[] body = answer.body().getBytes();
        exchange.getResponseHeaders().add("Content-Type", "application/json");
        exchange.getResponseHeaders().add("X-Request-Id", "from-the-service");
        exchange.sendResponseHeaders(answer.status(), body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    String url(String name) {
        return "http://localhost:" + servers.get(name).getAddress().getPort();
    }

    void reset() {
        received.clear();
        answers.clear();
    }
}
