package com.shopsphere.common.fault;

import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Remembers until when each fault is active. Every service has its own faults, which end by themselves. */
public class FaultSimulator {

    public static final String PROFILE = "fault-simulation";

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

    public boolean isActive(FaultType type) {
        return Instant.now().isBefore(endTimes.getOrDefault(type, Instant.MIN));
    }

    Map<FaultType, Instant> active() {
        endTimes.keySet().removeIf(type -> !isActive(type));
        return Map.copyOf(endTimes);
    }
}
