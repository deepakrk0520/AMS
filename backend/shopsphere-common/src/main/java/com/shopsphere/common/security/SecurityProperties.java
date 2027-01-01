package com.shopsphere.common.security;

import java.util.List;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

/**
 * @param issuer who signs the tokens
 * @param audience for whom the tokens must be
 * @param jwkSetUri where Keycloak publishes its public keys
 * @param publicPaths paths that need no token, apart from the health checks
 */
@ConfigurationProperties("app.security")
public record SecurityProperties(String issuer, String audience, String jwkSetUri,
        @DefaultValue List<String> publicPaths) {
}
