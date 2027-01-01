package com.shopsphere.common.security;

import java.net.MalformedURLException;
import java.net.URI;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.jwk.source.JWKSource;
import com.nimbusds.jose.jwk.source.JWKSourceBuilder;
import com.nimbusds.jose.proc.JWSVerificationKeySelector;
import com.nimbusds.jose.proc.SecurityContext;
import com.nimbusds.jwt.proc.DefaultJWTProcessor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtClaimNames;
import org.springframework.security.oauth2.jwt.JwtClaimValidator;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;

/**
 * How a service checks a token without asking Keycloak: with its public key (Access Token pattern). Nobody but
 * Keycloak can sign, because only it has the private key.
 */
@Configuration
class TokenConfig {

    private static final Duration KEYS_LAST = Duration.ofHours(24);

    /** Only for the keys of Keycloak. If it is down, the keys that are already known stay valid. */
    @Bean
    @ConditionalOnMissingBean
    JWKSource<SecurityContext> publicKeys(SecurityProperties properties) throws MalformedURLException {
        return JWKSourceBuilder.create(URI.create(properties.jwkSetUri()).toURL())
                .retrying(true)
                .outageTolerant(KEYS_LAST.toMillis())
                .build();
    }

    /** Accepts only RS256, our issuer, tokens that are meant for our services, and none that have expired. */
    @Bean
    @ConditionalOnMissingBean
    JwtDecoder jwtDecoder(JWKSource<SecurityContext> publicKeys, SecurityProperties properties) {
        DefaultJWTProcessor<SecurityContext> processor = new DefaultJWTProcessor<>();
        processor.setJWSKeySelector(new JWSVerificationKeySelector<>(JWSAlgorithm.RS256, publicKeys));
        processor.setJWTClaimsSetVerifier((claims, context) -> { }); // the validator below does it
        NimbusJwtDecoder decoder = new NimbusJwtDecoder(processor);
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
                JwtValidators.createDefaultWithIssuer(properties.issuer()),
                new JwtClaimValidator<List<String>>(JwtClaimNames.AUD,
                        audience -> audience != null && audience.contains(properties.audience()))));
        return decoder;
    }

    /** People have roles, services have a scope. */
    @Bean
    JwtAuthenticationConverter tokenConverter() {
        JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(TokenConfig::authorities);
        return converter;
    }

    private static Collection<GrantedAuthority> authorities(Jwt token) {
        List<GrantedAuthority> authorities = new ArrayList<>();
        if (token.hasClaim("roles")) {
            token.getClaimAsStringList("roles").forEach(
                    role -> authorities.add(new SimpleGrantedAuthority("ROLE_" + role)));
        }
        if (token.hasClaim("scope")) {
            token.getClaimAsStringList("scope").forEach(
                    scope -> authorities.add(new SimpleGrantedAuthority("SCOPE_" + scope)));
        }
        return authorities;
    }
}
