package com.shopsphere.api.fault;

import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/** Remembers until when each fault is active. Faults end by themselves. */
@Component
@Profile(FaultSimulator.PROFILE)
class FaultSimulator {

    static final String PROFILE = "fault-simulation";

    private static final Logger log = LoggerFactory.getLogger(FaultSimulator.class);

    private final Map<FaultType, Instant> endTimes = new ConcurrentHashMap<>();

    void start(FaultType type, Duration duration) {
        endTimes.put(type, Instant.now().plus(duration));
        log.warn("Fault simulation started: type={}, seconds={}", type, duration.toSeconds());
    }

    void stop(FaultType type) {
        endTimes.remove(type);
        log.warn("Fault simulation stopped: type={}", type);
    }

    boolean isActive(FaultType type) {
        return Instant.now().isBefore(endTimes.getOrDefault(type, Instant.MIN));
    }

    Map<FaultType, Instant> active() {
        endTimes.keySet().removeIf(type -> !isActive(type));
        return Map.copyOf(endTimes);
    }
}
