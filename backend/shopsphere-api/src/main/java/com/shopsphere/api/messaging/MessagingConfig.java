package com.shopsphere.api.messaging;

import com.fasterxml.jackson.databind.ObjectMapper;

import org.springframework.amqp.AmqpRejectAndDontRequeueException;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.amqp.rabbit.retry.MessageRecoverer;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.dao.DataAccessException;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.transaction.TransactionException;

import com.shopsphere.api.exception.PaymentUnavailableException;

/**
 * One exchange for all events. Every consumer has its own queue and chooses the event types it wants
 * (Publish-Subscribe). What happens to a message that cannot be handled depends on the reason:
 *
 * <pre>
 * payments --- temporary problem, for example an outage ---> payments.retry --- after 30 seconds ---> payments
 *     |
 *     +------- any other problem ---> payments.failed (Dead Letter Queue), where a person looks at it
 * </pre>
 */
@Configuration
@EnableScheduling
class MessagingConfig {

    /** The name of the default exchange. It delivers directly to the queue with the given name. */
    private static final String DIRECT = "";

    private final String queueName;

    MessagingConfig(@Value("${app.messaging.payment-queue}") String queueName) {
        this.queueName = queueName;
    }

    @Bean
    Declarables paymentMessaging(@Value("${app.messaging.exchange}") String exchangeName,
            @Value("${app.messaging.retry-delay-ms}") int retryDelay) {
        TopicExchange exchange = new TopicExchange(exchangeName);
        Queue queue = QueueBuilder.durable(queueName)
                .deadLetterExchange(DIRECT).deadLetterRoutingKey(retryName()).build();
        Queue retry = QueueBuilder.durable(retryName()).ttl(retryDelay)
                .deadLetterExchange(DIRECT).deadLetterRoutingKey(queueName).build();
        Queue failed = QueueBuilder.durable(failedName()).build();
        Binding cancelled = BindingBuilder.bind(queue).to(exchange).with("order.cancelled");
        Binding paymentFailed = BindingBuilder.bind(queue).to(exchange).with("order.payment-failed");
        return new Declarables(exchange, queue, retry, failed, cancelled, paymentFailed);
    }

    /** Called when a message has failed several times in a row. */
    @Bean
    MessageRecoverer failedMessages(RabbitTemplate rabbit) {
        return (message, error) -> {
            if (isTemporary(error)) {
                // Refused messages go to the retry queue.
                throw new AmqpRejectAndDontRequeueException("Will be tried again", error);
            }
            rabbit.send(DIRECT, failedName(), message);
        };
    }

    @Bean
    Jackson2JsonMessageConverter jsonMessages(ObjectMapper json) {
        return new Jackson2JsonMessageConverter(json);
    }

    private static boolean isTemporary(Throwable error) {
        return switch (error) {
            case PaymentUnavailableException provider -> true;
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
