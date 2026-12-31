package com.shopsphere.api.fault;

import java.time.Duration;
import java.time.Instant;
import java.util.Map;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;

import org.springframework.context.annotation.Profile;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Exists only with the profile {@code fault-simulation}, and only for admins (see SecurityConfig). */
@RestController
@RequestMapping("/api/v1/admin/faults")
@Profile(FaultSimulator.PROFILE)
class FaultController {

    private final FaultSimulator faults;

    FaultController(FaultSimulator faults) {
        this.faults = faults;
    }

    /** The active faults and when each one ends. */
    @GetMapping
    Map<FaultType, Instant> list() {
        return faults.active();
    }

    @PutMapping("/{type}")
    Map<FaultType, Instant> start(@PathVariable FaultType type,
            @RequestParam(defaultValue = "60") @Min(1) @Max(3600) int seconds) {
        faults.start(type, Duration.ofSeconds(seconds));
        return faults.active();
    }

    @DeleteMapping("/{type}")
    Map<FaultType, Instant> stop(@PathVariable FaultType type) {
        faults.stop(type);
        return faults.active();
    }
}
