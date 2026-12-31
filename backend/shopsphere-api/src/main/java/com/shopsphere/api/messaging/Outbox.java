package com.shopsphere.api.messaging;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;

import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Transactional Outbox: stores events in the same transaction as the change they report. Either both
 * are saved or neither is. {@link OutboxRelay} sends them afterwards.
 */
@Component
class Outbox {

    private final OutboxRepository messages;
    private final ObjectMapper json;

    Outbox(OutboxRepository messages, ObjectMapper json) {
        this.messages = messages;
        this.json = json;
    }

    /** MANDATORY: without a surrounding transaction the guarantee would be lost, so that is an error. */
    @EventListener
    @Transactional(propagation = Propagation.MANDATORY)
    public void store(IntegrationEvent event) throws JsonProcessingException {
        messages.save(new OutboxMessage(event.type(), json.writeValueAsString(event)));
    }
}
