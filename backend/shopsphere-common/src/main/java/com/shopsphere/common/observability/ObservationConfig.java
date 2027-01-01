package com.shopsphere.common.observability;

import io.micrometer.observation.ObservationPredicate;
import io.micrometer.tracing.Tracer;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.server.observation.ServerRequestObservationContext;

@Configuration
class ObservationConfig {

    /** Health checks and Prometheus scrapes run all the time and would hide the real requests. */
    @Bean
    ObservationPredicate ignoreActuatorRequests() {
        return (name, context) -> !(context instanceof ServerRequestObservationContext request
                && request.getCarrier().getRequestURI().startsWith("/actuator"));
    }

    /** SQL is only interesting as part of a trace. Background jobs, such as the outbox relay every second, have none. */
    @Bean
    ObservationPredicate ignoreSqlOutsideOfTraces(ObjectProvider<Tracer> tracer) {
        return (name, context) -> !name.startsWith("jdbc.") || tracer.getObject().currentSpan() != null;
    }
}
