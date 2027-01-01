package com.shopsphere.common.events;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.transaction.annotation.Transactional;

/** Takes events from the queue of this service and passes each one to its {@link EventHandler}. */
class EventConsumer {

    private static final Logger log = LoggerFactory.getLogger(EventConsumer.class);

    private final Map<String, EventHandler<?>> handlers;
    private final Inbox inbox;
    private final ObjectMapper json;

    EventConsumer(List<EventHandler<?>> handlers, Inbox inbox, ObjectMapper json) {
        this.handlers = handlers.stream().collect(Collectors.toMap(EventHandler::type, handler -> handler));
        this.inbox = inbox;
        this.json = json;
    }

    @RabbitListener(queues = "${app.messaging.queue}")
    @Transactional
    public void on(Message message) throws IOException {
        String type = message.getMessageProperties().getType();
        if (inbox.add(message.getMessageProperties().getMessageId())) {
            handle(handlers.get(type), message);
            log.info("Event handled: type={}", type);
        }
    }

    private <T> void handle(EventHandler<T> handler, Message message) throws IOException {
        handler.action().accept(json.readValue(message.getBody(), handler.payload()));
    }
}
