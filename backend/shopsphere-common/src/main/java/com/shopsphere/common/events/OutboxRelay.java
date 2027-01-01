package com.shopsphere.common.events;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import io.micrometer.core.instrument.MeterRegistry;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.TaskScheduler;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.transaction.event.TransactionalEventListener;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Sends the stored events to RabbitMQ. If RabbitMQ is down, they simply wait. An event can be sent twice, for
 * example when the service stops right after sending. That is why every consumer has an {@link Inbox}.
 */
class OutboxRelay {

    private static final Logger log = LoggerFactory.getLogger(OutboxRelay.class);
    private static final long CONFIRM_TIMEOUT_MS = 5_000;

    private final JdbcClient jdbc;
    private final RabbitTemplate rabbit;
    private final TransactionTemplate transaction;
    private final TaskScheduler scheduler;

    OutboxRelay(JdbcClient jdbc, RabbitTemplate rabbit, TransactionTemplate transaction, TaskScheduler scheduler,
            MeterRegistry metrics) {
        this.jdbc = jdbc;
        this.rabbit = rabbit;
        this.transaction = transaction;
        this.scheduler = scheduler;
        metrics.gauge("shopsphere.outbox.waiting", this, OutboxRelay::countWaiting);
    }

    /** The normal case: the event leaves right after the commit, without making the request wait for it. */
    @TransactionalEventListener
    void sendSoon(IntegrationEvent event) {
        scheduler.schedule(this::sendWaiting, Instant.now());
    }

    /** The safety net: events that could not be sent at once. */
    @Scheduled(fixedDelayString = "${app.messaging.relay-interval}")
    void sendWaiting() {
        transaction.executeWithoutResult(status -> send(lockWaiting()));
    }

    /** Skips rows that another instance of this service is sending at this moment. */
    private List<StoredEvent> lockWaiting() {
        return jdbc.sql("""
                select id, type, payload, trace_parent from outbox_messages where published_at is null
                order by created_at limit 50 for update skip locked
                """).query(StoredEvent.class).list();
    }

    private void send(List<StoredEvent> waiting) {
        if (waiting.isEmpty()) {
            return;
        }
        try {
            // RabbitMQ has to confirm all of them before they count as sent.
            rabbit.invoke(channel -> {
                waiting.forEach(event -> channel.send(event.type(), event.toMessage()));
                channel.waitForConfirmsOrDie(CONFIRM_TIMEOUT_MS);
                return null;
            });
            jdbc.sql("update outbox_messages set published_at = now() where id in (:ids)")
                    .param("ids", waiting.stream().map(StoredEvent::id).toList()).update();
        } catch (AmqpException ex) {
            log.warn("RabbitMQ is not reachable, {} events have to wait: {}", waiting.size(), ex.getMessage());
        }
    }

    @Scheduled(cron = "0 0 3 * * *")
    void deleteOld() {
        jdbc.sql("delete from outbox_messages where published_at < now() - interval '7 days'").update();
    }

    private long countWaiting() {
        return jdbc.sql("select count(*) from outbox_messages where published_at is null")
                .query(Long.class).single();
    }

    record StoredEvent(UUID id, String type, String payload, String traceParent) {

        Message toMessage() {
            return MessageBuilder.withBody(payload.getBytes(StandardCharsets.UTF_8))
                    .setContentType(MessageProperties.CONTENT_TYPE_JSON)
                    .setType(type)
                    .setMessageId(id.toString())
                    .setHeader("traceparent", traceParent)
                    .build();
        }
    }
}
