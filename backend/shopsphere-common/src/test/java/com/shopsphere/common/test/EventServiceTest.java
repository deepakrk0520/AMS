package com.shopsphere.common.test;

import static org.awaitility.Awaitility.await;

import java.time.Duration;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import org.awaitility.core.ThrowingRunnable;
import org.junit.jupiter.api.BeforeAll;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;

/** For services that send and receive events. The test plays the part of the other services. */
public abstract class EventServiceTest extends ServiceTest {

    @Autowired
    protected JdbcClient jdbc;
    @Autowired
    protected RabbitTemplate rabbit;
    @Value("${app.messaging.queue}")
    protected String queue;

    /** May do everything, unlike the login of this service. */
    private static RabbitTemplate otherServices;

    @BeforeAll
    static void connect() {
        otherServices = TestEnvironment.Rabbit.admin();
    }

    /** Sends an event as another service would. */
    protected void receive(String type, String json) {
        receive(type, json, UUID.randomUUID());
    }

    protected void receive(String type, String json, UUID messageId) {
        Message message = MessageBuilder.withBody(json.getBytes())
                .setContentType("application/json").setType(type).setMessageId(messageId.toString()).build();
        otherServices.send("shopsphere.events", type, message);
    }

    /** The events of one type that mention the given id and have arrived at RabbitMQ. */
    protected List<String> sentEvents(String type, Object id) {
        return jdbc.sql("""
                select payload from outbox_messages
                where type = ? and payload like '%' || ? || '%' and published_at is not null order by created_at
                """).params(type, id.toString()).query(String.class).list();
    }

    protected static void eventually(ThrowingRunnable assertion) {
        await().atMost(Duration.ofSeconds(20)).pollInterval(Duration.ofMillis(50)).untilAsserted(assertion);
    }

    protected static List<Integer> runTogether(List<Callable<Integer>> calls) throws InterruptedException {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            return executor.invokeAll(calls).stream().map(Future::resultNow).toList();
        }
    }
}
