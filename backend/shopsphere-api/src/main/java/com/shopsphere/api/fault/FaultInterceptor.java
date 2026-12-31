package com.shopsphere.api.fault;

import java.util.concurrent.ThreadLocalRandom;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/** Disturbs API requests while a fault is active. Admin and login requests are left alone. */
@Component
@Profile(FaultSimulator.PROFILE)
class FaultInterceptor implements HandlerInterceptor, WebMvcConfigurer {

    private final FaultSimulator faults;
    private final JdbcTemplate jdbc;

    FaultInterceptor(FaultSimulator faults, JdbcTemplate jdbc) {
        this.faults = faults;
        this.jdbc = jdbc;
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(this).addPathPatterns("/api/v1/**")
                .excludePathPatterns("/api/v1/admin/**", "/api/v1/auth/**");
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler)
            throws InterruptedException {
        if (faults.isActive(FaultType.LATENCY)) {
            Thread.sleep(2000);
        }
        if (faults.isActive(FaultType.SLOW_DATABASE)) {
            jdbc.execute("SELECT pg_sleep(1)");
        }
        if (faults.isActive(FaultType.ERRORS) && ThreadLocalRandom.current().nextBoolean()) {
            throw new IllegalStateException("Simulated application error");
        }
        return true;
    }
}
