package com.shopsphere.common.test;

import java.io.IOException;
import java.io.OutputStream;
import java.io.UncheckedIOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.NoSuchAlgorithmException;
import java.util.Base64;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.util.ClassUtils;
import org.testcontainers.containers.GenericContainer;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.containers.RabbitMQContainer;
import org.testcontainers.utility.MountableFile;

/**
 * Real PostgreSQL, RabbitMQ and Redis in containers that only exist during the tests, so the databases on your
 * computer are never touched. A service gets only those that it uses. The containers live as long as the JVM.
 */
final class TestEnvironment {

    static final KeyPair KEYS = newKeys();
    private static final HttpServer IDENTITY = startIdentity();

    private TestEnvironment() {
    }

    static void register(DynamicPropertyRegistry properties) {
        properties.add("IDENTITY_URL", () -> "http://localhost:" + IDENTITY.getAddress().getPort());
        properties.add("JWT_PRIVATE_KEY", TestEnvironment::privateKey);
        properties.add("ORDER_SERVICE_SECRET", () -> "test-secret-test-secret-test-secret");
        if (uses("org.postgresql.Driver")) {
            startPostgres(properties);
        }
        if (uses("org.springframework.amqp.rabbit.core.RabbitTemplate")) {
            startRabbit(properties);
        }
        if (uses("org.springframework.data.redis.core.StringRedisTemplate")) {
            startRedis(properties);
        }
    }

    private static void startPostgres(DynamicPropertyRegistry properties) {
        Postgres.CONTAINER.start();
        properties.add("DB_HOST", Postgres.CONTAINER::getHost);
        properties.add("DB_PORT", () -> Postgres.CONTAINER.getMappedPort(5432));
    }

    private static void startRabbit(DynamicPropertyRegistry properties) {
        Rabbit.CONTAINER.start();
        properties.add("RABBITMQ_HOST", Rabbit.CONTAINER::getHost);
        properties.add("RABBITMQ_AMQP_PORT", Rabbit.CONTAINER::getAmqpPort);
        properties.add("RABBITMQ_DEFAULT_USER", Rabbit.CONTAINER::getAdminUsername);
        properties.add("RABBITMQ_DEFAULT_PASS", Rabbit.CONTAINER::getAdminPassword);
    }

    private static void startRedis(DynamicPropertyRegistry properties) {
        Redis.CONTAINER.start();
        properties.add("SPRING_DATA_REDIS_HOST", Redis.CONTAINER::getHost);
        properties.add("SPRING_DATA_REDIS_PORT", Redis.CONTAINER::getFirstMappedPort);
    }

    private static boolean uses(String className) {
        return ClassUtils.isPresent(className, TestEnvironment.class.getClassLoader());
    }

    /** The part of identity-service that the other services need: its public key and a token for them. */
    private static HttpServer startIdentity() {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
            server.createContext("/oauth2/jwks", exchange -> answer(exchange, Caller.publicKeys()));
            server.createContext("/oauth2/token", exchange -> answer(exchange, """
                    {"access_token": "%s", "token_type": "Bearer", "expires_in": 600}"""
                    .formatted(Caller.service().token())));
            server.start();
            return server;
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    private static void answer(HttpExchange exchange, String json) throws IOException {
        byte[] body = json.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().add("Content-Type", "application/json");
        exchange.sendResponseHeaders(200, body.length);
        try (exchange; OutputStream out = exchange.getResponseBody()) {
            out.write(body);
        }
    }

    private static KeyPair newKeys() {
        try {
            KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
            generator.initialize(2048);
            return generator.generateKeyPair();
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException(ex);
        }
    }

    static String privateKey() {
        return Base64.getEncoder().encodeToString(KEYS.getPrivate().getEncoded());
    }

    /** Set up with the same script as the real database, so the services have the same limited rights here. */
    private static class Postgres {

        static final PostgreSQLContainer<?> CONTAINER = new PostgreSQLContainer<>("postgres:16-alpine")
                .withDatabaseName("shopsphere")
                .withCopyFileToContainer(
                        MountableFile.forHostPath("../../infrastructure/docker/create-service-schemas.sh", 0755),
                        "/docker-entrypoint-initdb.d/create-service-schemas.sh");
    }

    private static class Rabbit {

        static final RabbitMQContainer CONTAINER = new RabbitMQContainer("rabbitmq:3.13-management-alpine");
    }

    private static class Redis {

        static final GenericContainer<?> CONTAINER = new GenericContainer<>("redis:7-alpine").withExposedPorts(6379);
    }
}
