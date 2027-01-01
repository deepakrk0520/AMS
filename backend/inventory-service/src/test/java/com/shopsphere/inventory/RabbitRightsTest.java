package com.shopsphere.inventory;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.assertj.core.api.ThrowableAssert.ThrowingCallable;
import org.junit.jupiter.api.Test;

import com.shopsphere.common.test.EventServiceTest;

/** What the login of inventory-service may do at RabbitMQ. The other logins follow the same rules. */
class RabbitRightsTest extends EventServiceTest {

    private static final String EVENTS = "shopsphere.events";

    @Test
    void sendsOnlyItsOwnEvents() {
        assertThatCode(() -> sendAndConfirm(EVENTS, "availability.changed")).doesNotThrowAnyException();
        assertRefused(() -> sendAndConfirm(EVENTS, "order.cancelled"));
    }

    @Test
    void writesIntoNoQueueOfOthers() {
        assertRefused(() -> sendAndConfirm("", "shopsphere.payment-service"));
        assertRefused(() -> sendAndConfirm("shopsphere.payment-service", "shopsphere.payment-service"));
    }

    @Test
    void readsNoQueueOfOthers() {
        assertRefused(() -> rabbit.receive("shopsphere.payment-service"));
    }

    @Test
    void subscribesOnlyToTheEventsItHandles() {
        assertThatCode(() -> rabbit.execute(channel -> channel.queueBind(queue, EVENTS, "order.cancelled")))
                .doesNotThrowAnyException();
        assertRefused(() -> rabbit.execute(channel -> channel.queueBind(queue, EVENTS, "order.placed")));
    }

    @Test
    void createsAndDeletesNothingOfOthers() {
        assertRefused(() -> rabbit.execute(channel -> channel.queueDeclare("shopsphere.x", true, false, false, null)));
        assertRefused(() -> rabbit.execute(channel -> channel.exchangeDelete(EVENTS)));
    }

    private void sendAndConfirm(String exchange, String type) {
        rabbit.invoke(channel -> {
            channel.convertAndSend(exchange, type, "{}");
            channel.waitForConfirmsOrDie(5_000);
            return null;
        });
    }

    private static void assertRefused(ThrowingCallable action) {
        assertThatThrownBy(action).satisfies(error -> assertThat(error).hasStackTraceContaining("ACCESS_REFUSED"));
    }
}
