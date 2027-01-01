package com.shopsphere.common.observability;

import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.context.annotation.Import;

@AutoConfiguration
@Import({ RequestLoggingFilter.class, LifecycleLogger.class, ObservationConfig.class })
public class ObservabilityAutoConfiguration {
}
