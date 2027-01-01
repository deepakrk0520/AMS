package com.shopsphere.common.security;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.security.authentication.ProviderManager;
import org.springframework.security.authentication.dao.DaoAuthenticationProvider;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Metrics are not public. Prometheus reads them with a user name and a password of its own. Without a configured
 * password this user does not exist, and nobody gets in.
 */
@Configuration
class ActuatorSecurityConfig {

    private static final String ACTUATOR_ROLE = "ACTUATOR";

    @Bean
    @Order(1)
    SecurityFilterChain actuatorSecurity(HttpSecurity http,
            @Value("${app.security.actuator.username}") String username,
            @Value("${app.security.actuator.password}") String password) throws Exception {
        InMemoryUserDetailsManager users = new InMemoryUserDetailsManager();
        if (!password.isBlank()) {
            // {noop}: the password comes from the configuration in plain text anyway, and a hash on every scrape
            // would cost a lot of CPU time.
            users.createUser(User.withUsername(username).password("{noop}" + password).roles(ACTUATOR_ROLE).build());
        }
        return http
                .securityMatcher("/actuator/metrics/**", "/actuator/prometheus")
                .authenticationManager(new ProviderManager(new DaoAuthenticationProvider(users)))
                .csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .authorizeHttpRequests(auth -> auth.anyRequest().hasRole(ACTUATOR_ROLE))
                .httpBasic(Customizer.withDefaults())
                .build();
    }
}
