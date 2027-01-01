package com.shopsphere.common.observability;

import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.ContextClosedEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.env.Environment;

/** Explicit, greppable start/stop markers for incident timelines. */
class LifecycleLogger {

    private static final Logger log = LoggerFactory.getLogger(LifecycleLogger.class);

    private final Environment environment;

    LifecycleLogger(Environment environment) {
        this.environment = environment;
    }

    @EventListener
    void onReady(ApplicationReadyEvent event) {
        log.info("{} started: port={}, profiles={}", name(), environment.getProperty("local.server.port"),
                List.of(environment.getActiveProfiles()));
    }

    @EventListener
    void onClosing(ContextClosedEvent event) {
        log.info("{} shutting down", name());
    }

    private String name() {
        return environment.getProperty("spring.application.name");
    }
}
