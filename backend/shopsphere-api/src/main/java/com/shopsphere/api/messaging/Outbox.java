package com.shopsphere.api.messaging;

import java.util.HashMap;
import java.util.Map;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;

import io.micrometer.tracing.Tracer;
import io.micrometer.tracing.propagation.Propagator;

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
    private final Tracer tracer;
    private final Propagator propagator;

    Outbox(OutboxRepository messages, ObjectMapper json, Tracer tracer, Propagator propagator) {
        this.messages = messages;
        this.json = json;
        this.tracer = tracer;
        this.propagator = propagator;
    }

    /** MANDATORY: without a surrounding transaction the guarantee would be lost, so that is an error. */
    @EventListener
    @Transactional(propagation = Propagation.MANDATORY)
    public void store(IntegrationEvent event) throws JsonProcessingException {
        messages.save(new OutboxMessage(event.type(), json.writeValueAsString(event), traceParent()));
    }

    private String traceParent() {
        Map<String, String> headers = new HashMap<>();
        if (tracer.currentSpan() != null) {
            propagator.inject(tracer.currentTraceContext().context(), headers, Map::put);
        }
        return headers.get("traceparent");
    }
}
