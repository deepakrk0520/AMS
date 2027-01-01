package com.shopsphere.common.events;

import java.util.ArrayList;
import java.util.List;

import org.springframework.amqp.AmqpRejectAndDontRequeueException;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Declarable;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.amqp.rabbit.retry.MessageRecoverer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.transaction.TransactionException;

/**
 * The queue of a service that subscribes to events. All instances of the service share it, so each event is
 * handled by one of them (Competing Consumers). What happens to an event that cannot be handled depends on the reason:
 *
 * <pre>
 * shopsphere.X --- temporary problem, for example an outage ---> shopsphere.X.retry --- after 30 seconds ---> shopsphere.X
 *     |
 *     +----------- any other problem ---> shopsphere.X.failed (Dead Letter Queue), where a person looks at it
 * </pre>
 */
@Configuration
@ConditionalOnBean(EventHandler.class)
@Import({ EventConsumer.class, Inbox.class })
class ConsumerConfig {

    /** The name of the default exchange. It delivers directly to the queue with the given name. */
    private static final String DIRECT = "";

    private final String queueName;

    ConsumerConfig(@Value("${app.messaging.queue}") String queueName) {
        this.queueName = queueName;
    }

    @Bean
    Declarables eventQueues(TopicExchange events, List<EventHandler<?>> handlers,
            @Value("${app.messaging.retry-delay-ms}") int retryDelay) {
        Queue queue = QueueBuilder.durable(queueName)
                .deadLetterExchange(DIRECT).deadLetterRoutingKey(retryName()).build();
        Queue retry = QueueBuilder.durable(retryName()).ttl(retryDelay)
                .deadLetterExchange(DIRECT).deadLetterRoutingKey(queueName).build();
        List<Declarable> all = new ArrayList<>(List.of(queue, retry, QueueBuilder.durable(failedName()).build()));
        handlers.forEach(handler -> all.add(BindingBuilder.bind(queue).to(events).with(handler.type())));
        return new Declarables(all);
    }

    /** Called when an event has failed several times in a row. */
    @Bean
    MessageRecoverer failedEvents(RabbitTemplate rabbit) {
        return (message, error) -> {
            if (isTemporary(error)) {
                // Refused messages go to the retry queue.
                throw new AmqpRejectAndDontRequeueException("Will be tried again", error);
            }
            rabbit.send(DIRECT, failedName(), message);
        };
    }

    private static boolean isTemporary(Throwable error) {
        return switch (error) {
            case DataIntegrityViolationException wrongData -> false;
            case DataAccessException database -> true;
            case TransactionException database -> true;
            case Throwable other when other.getCause() != null -> isTemporary(other.getCause());
            default -> false;
        };
    }

    private String retryName() {
        return queueName + ".retry";
    }

    private String failedName() {
        return queueName + ".failed";
    }
}
