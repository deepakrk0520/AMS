package com.shopsphere.common.events;

import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.ConditionalOnClass;
import org.springframework.boot.autoconfigure.task.TaskSchedulingAutoConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.scheduling.annotation.EnableScheduling;

/** Active in every service that has {@code spring-boot-starter-amqp}. One exchange serves all events. */
@AutoConfiguration(before = TaskSchedulingAutoConfiguration.class)
@ConditionalOnClass(RabbitTemplate.class)
@EnableScheduling
@Import({ Outbox.class, OutboxRelay.class, ConsumerConfig.class })
public class EventsAutoConfiguration {

    @Bean
    TopicExchange events(@Value("${app.messaging.exchange}") String name) {
        TopicExchange exchange = new TopicExchange(name);
        exchange.setShouldDeclare(false); // it belongs to all services, so none of them may create or delete it
        return exchange;
    }
}
