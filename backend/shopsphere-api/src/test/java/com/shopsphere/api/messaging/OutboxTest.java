package com.shopsphere.api.messaging;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.awaitility.Awaitility.await;

import java.time.Duration;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.transaction.IllegalTransactionStateException;
import org.springframework.transaction.support.TransactionTemplate;

import com.shopsphere.api.order.OrderCancelled;
import com.shopsphere.api.support.ApiIntegrationTest;

class OutboxTest extends ApiIntegrationTest {

    private static final Duration PATIENCE = Duration.ofSeconds(40);

    @Autowired
    private ApplicationEventPublisher events;
    @Autowired
    private TransactionTemplate transaction;
    @Autowired
    private OutboxRepository messages;
    @Autowired
    private RabbitTemplate rabbit;

    @Test
    void anEventIsStoredOnlyIfTheTransactionSucceeds() {
        String orderId = UUID.randomUUID().toString();
        transaction.executeWithoutResult(status -> {
            events.publishEvent(new OrderCancelled(UUID.fromString(orderId)));
            status.setRollbackOnly();
        });
        assertThat(messages.findAll()).noneMatch(message -> message.getPayload().contains(orderId));
    }

    @Test
    void anEventWithoutATransactionIsAnError() {
        assertThatThrownBy(() -> events.publishEvent(new OrderCancelled(UUID.randomUUID())))
                .isInstanceOf(IllegalTransactionStateException.class);
    }

    @Test
    void aMessageThatCanNeverSucceedEndsInTheFailedQueue() {
        // This order does not exist.
        String orderId = UUID.randomUUID().toString();
        transaction.executeWithoutResult(
                status -> events.publishEvent(new OrderCancelled(UUID.fromString(orderId))));

        await().atMost(PATIENCE).until(() -> {
            Message failed = rabbit.receive("api-test.payments.failed");
            return failed != null && new String(failed.getBody()).contains(orderId);
        });
        assertThat(messages.findAll()).filteredOn(message -> message.getPayload().contains(orderId))
                .singleElement().satisfies(message -> assertThat(message.getType()).isEqualTo("order.cancelled"));
    }
}
