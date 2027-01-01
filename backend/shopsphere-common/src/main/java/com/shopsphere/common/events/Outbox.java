package com.shopsphere.common.events;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.micrometer.tracing.Tracer;
import io.micrometer.tracing.propagation.Propagator;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Transactional Outbox: stores events in the same transaction as the change they report. Either both
 * are saved or neither is. {@link OutboxRelay} sends them afterwards.
 */
class Outbox {

    private final JdbcClient jdbc;
    private final ObjectMapper json;
    private final Tracer tracer;
    private final Propagator propagator;

    Outbox(JdbcClient jdbc, ObjectMapper json, Tracer tracer, Propagator propagator) {
        this.jdbc = jdbc;
        this.json = json;
        this.tracer = tracer;
        this.propagator = propagator;
    }

    /** MANDATORY: without a surrounding transaction the guarantee would be lost, so that is an error. */
    @EventListener
    @Transactional(propagation = Propagation.MANDATORY)
    public void store(IntegrationEvent event) throws JsonProcessingException {
        jdbc.sql("""
                insert into outbox_messages (id, type, payload, trace_parent, created_at)
                values (:id, :type, :payload, :traceParent, now())
                """)
                .param("id", UUID.randomUUID())
                .param("type", event.type())
                .param("payload", json.writeValueAsString(event))
                .param("traceParent", traceParent())
                .update();
    }

    private String traceParent() {
        Map<String, String> headers = new HashMap<>();
        if (tracer.currentSpan() != null) {
            propagator.inject(tracer.currentTraceContext().context(), headers, Map::put);
        }
        return headers.get("traceparent");
    }
}
