package com.shopsphere.api.messaging;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;

import io.micrometer.core.instrument.MeterRegistry;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * Sends the stored events to RabbitMQ. If RabbitMQ is down, they simply wait. An event can be sent
 * twice, for example when the API stops right after sending, so consumers must tolerate repetition.
 */
@Component
class OutboxRelay {

    private static final Logger log = LoggerFactory.getLogger(OutboxRelay.class);
    private static final Duration KEEP_PUBLISHED = Duration.ofDays(7);
    private static final long CONFIRM_TIMEOUT_MS = 5_000;

    private final OutboxRepository messages;
    private final RabbitTemplate rabbit;

    OutboxRelay(OutboxRepository messages, RabbitTemplate rabbit, MeterRegistry metrics) {
        this.messages = messages;
        this.rabbit = rabbit;
        metrics.gauge("shopsphere.outbox.waiting", messages, OutboxRepository::countByPublishedAtIsNull);
    }

    @Scheduled(fixedDelayString = "${app.messaging.relay-interval}")
    @Transactional
    public void sendWaiting() {
        var waiting = messages.lockWaiting();
        if (waiting.isEmpty()) {
            return;
        }
        try {
            // RabbitMQ has to confirm all of them before they count as sent.
            rabbit.invoke(channel -> {
                waiting.forEach(message -> channel.send(message.getType(), toAmqp(message)));
                channel.waitForConfirmsOrDie(CONFIRM_TIMEOUT_MS);
                return null;
            });
            waiting.forEach(OutboxMessage::markPublished);
        } catch (AmqpException ex) {
            log.warn("RabbitMQ is not reachable, {} events have to wait: {}", waiting.size(), ex.getMessage());
        }
    }

    @Scheduled(cron = "0 0 3 * * *")
    @Transactional
    public void deleteOld() {
        messages.deletePublishedBefore(Instant.now().minus(KEEP_PUBLISHED));
    }

    private static Message toAmqp(OutboxMessage message) {
        return MessageBuilder.withBody(message.getPayload().getBytes(StandardCharsets.UTF_8))
                .setContentType(MessageProperties.CONTENT_TYPE_JSON)
                .setType(message.getType())
                .setMessageId(message.getId().toString())
                .setHeader("traceparent", message.getTraceParent())
                .build();
    }
}
