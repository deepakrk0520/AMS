package com.shopsphere.inventory;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.Message;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.dao.QueryTimeoutException;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.IllegalTransactionStateException;
import org.springframework.transaction.support.TransactionTemplate;

import com.shopsphere.common.events.EventHandler;
import com.shopsphere.common.events.IntegrationEvent;
import com.shopsphere.common.test.EventServiceTest;

/**
 * How events travel: outbox, inbox, retry queue and failed queue. The same code works in every service. It uses an
 * event and a queue that exist only here, so it needs the login of the RabbitMQ admin.
 */
@Import(EventDeliveryTest.TestHandler.class)
@TestPropertySource(properties = { "app.messaging.queue=shopsphere.delivery-test",
        "spring.rabbitmq.username=guest", "spring.rabbitmq.password=guest" })
class EventDeliveryTest extends EventServiceTest {

    record TestEvent(UUID id) implements IntegrationEvent {

        @Override
        public String type() {
            return "test.event";
        }
    }

    private static final List<UUID> HANDLED = new CopyOnWriteArrayList<>();
    private static volatile Consumer<TestEvent> action;

    @TestConfiguration
    static class TestHandler {

        @Bean
        EventHandler<TestEvent> testEvents() {
            return new EventHandler<>("test.event", TestEvent.class, event -> action.accept(event));
        }
    }

    @Autowired
    private ApplicationEventPublisher events;
    @Autowired
    private TransactionTemplate transaction;

    private final TestEvent event = new TestEvent(UUID.randomUUID());

    @BeforeEach
    void workNormally() {
        HANDLED.clear();
        action = handled -> HANDLED.add(handled.id());
    }

    private void publish() {
        transaction.executeWithoutResult(status -> events.publishEvent(event));
    }

    @Test
    void anEventArrives() {
        publish();
        eventually(() -> assertThat(HANDLED).containsExactly(event.id()));
    }

    @Test
    void anEventIsStoredOnlyIfTheTransactionSucceeds() {
        transaction.executeWithoutResult(status -> {
            events.publishEvent(event);
            status.setRollbackOnly();
        });
        assertThat(jdbc.sql("select count(*) from outbox_messages where payload like '%' || ? || '%'")
                .param(event.id().toString()).query(Integer.class).single()).isZero();
    }

    @Test
    void anEventWithoutATransactionIsAnError() {
        assertThatThrownBy(() -> events.publishEvent(event)).isInstanceOf(IllegalTransactionStateException.class);
    }

    @Test
    void anEventThatArrivesTwiceTakesEffectOnce() {
        UUID messageId = UUID.randomUUID();
        UUID last = UUID.randomUUID();
        receive("test.event", "{\"id\": \"%s\"}".formatted(event.id()), messageId);
        receive("test.event", "{\"id\": \"%s\"}".formatted(event.id()), messageId);
        receive("test.event", "{\"id\": \"%s\"}".formatted(last));
        eventually(() -> assertThat(HANDLED).containsExactly(event.id(), last));
    }

    /** Three tries at once, then the retry queue, then again. */
    @Test
    void duringALongDisturbanceAnEventWaits() {
        int[] tries = { 0 };
        action = handled -> {
            if (++tries[0] <= 4) {
                throw new QueryTimeoutException("The database does not answer");
            }
            HANDLED.add(handled.id());
        };
        publish();
        eventually(() -> assertThat(HANDLED).containsExactly(event.id()));
        assertThat(tries[0]).isEqualTo(5);
    }

    @Test
    void anEventThatCanNeverSucceedEndsInTheFailedQueue() {
        action = handled -> {
            throw new IllegalStateException("A programming error");
        };
        publish();
        eventually(() -> {
            Message failed = rabbit.receive(queue + ".failed");
            assertThat(failed).isNotNull();
            assertThat(new String(failed.getBody())).contains(event.id().toString());
        });
    }
}
