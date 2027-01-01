package com.shopsphere.identity.token;

import java.time.Duration;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.core.AuthorizationGrantType;
import org.springframework.security.oauth2.core.ClientAuthenticationMethod;
import org.springframework.security.oauth2.server.authorization.client.InMemoryRegisteredClientRepository;
import org.springframework.security.oauth2.server.authorization.client.RegisteredClient;
import org.springframework.security.oauth2.server.authorization.client.RegisteredClientRepository;
import org.springframework.security.oauth2.server.authorization.config.annotation.web.configurers.OAuth2AuthorizationServerConfigurer;
import org.springframework.security.oauth2.server.authorization.settings.AuthorizationServerSettings;
import org.springframework.security.oauth2.server.authorization.settings.TokenSettings;
import org.springframework.security.web.SecurityFilterChain;

import com.shopsphere.common.security.SecurityProperties;

/**
 * Tokens for services (OAuth2 Client Credentials) and the public keys, with Spring Authorization Server:
 * {@code /oauth2/token} and {@code /oauth2/jwks}. The gateway has no route to them.
 */
@Configuration
class ServiceTokenConfig {

    /** The scope that opens the {@code /internal} endpoints of all services. */
    private static final String INTERNAL = "internal";

    @Bean
    @Order(0)
    SecurityFilterChain serviceTokens(HttpSecurity http) throws Exception {
        OAuth2AuthorizationServerConfigurer server = OAuth2AuthorizationServerConfigurer.authorizationServer();
        return http
                .securityMatcher(server.getEndpointsMatcher())
                .with(server, defaults -> { })
                .authorizeHttpRequests(auth -> auth.anyRequest().authenticated())
                .build();
    }

    @Bean
    AuthorizationServerSettings authorizationServerSettings(SecurityProperties security) {
        return AuthorizationServerSettings.builder().issuer(security.issuer()).build();
    }

    /** Only order-service calls other services, so it is the only client. */
    @Bean
    RegisteredClientRepository clients(TokenProperties properties, PasswordEncoder passwordEncoder) {
        return new InMemoryRegisteredClientRepository(RegisteredClient.withId("order-service")
                .clientId("order-service")
                .clientSecret(passwordEncoder.encode(properties.orderServiceSecret()))
                .clientAuthenticationMethod(ClientAuthenticationMethod.CLIENT_SECRET_BASIC)
                .authorizationGrantType(AuthorizationGrantType.CLIENT_CREDENTIALS)
                .scope(INTERNAL)
                .tokenSettings(TokenSettings.builder().accessTokenTimeToLive(Duration.ofMinutes(15)).build())
                .build());
    }
}
