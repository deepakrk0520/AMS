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
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;

/**
 * How a service checks a token without asking identity-service: with its public key (Access Token pattern).
 * Nobody but identity-service can sign, because only it has the private key.
 */
@Configuration
class TokenConfig {

    private static final Duration KEYS_LAST = Duration.ofHours(24);

    /** Only for the keys of identity-service. If it is down, the keys that are already known stay valid. */
    @Bean
    @ConditionalOnMissingBean
    JWKSource<SecurityContext> publicKeys(SecurityProperties properties) throws MalformedURLException {
        return JWKSourceBuilder.create(URI.create(properties.jwkSetUri()).toURL())
                .retrying(true)
                .outageTolerant(KEYS_LAST.toMillis())
                .build();
    }

    /** Accepts only RS256, our issuer and tokens that have not expired. A service can add more checks as beans. */
    @Bean
    @ConditionalOnMissingBean
    JwtDecoder jwtDecoder(JWKSource<SecurityContext> publicKeys, SecurityProperties properties,
            List<OAuth2TokenValidator<Jwt>> moreChecks) {
        DefaultJWTProcessor<SecurityContext> processor = new DefaultJWTProcessor<>();
        processor.setJWSKeySelector(new JWSVerificationKeySelector<>(JWSAlgorithm.RS256, publicKeys));
        processor.setJWTClaimsSetVerifier((claims, context) -> { }); // the validator below does it
        NimbusJwtDecoder decoder = new NimbusJwtDecoder(processor);
        List<OAuth2TokenValidator<Jwt>> checks = new ArrayList<>(moreChecks);
        checks.add(JwtValidators.createDefaultWithIssuer(properties.issuer()));
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(checks));
        return decoder;
    }

    /** People have a role, services have a scope. */
    @Bean
    JwtAuthenticationConverter tokenConverter() {
        JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(TokenConfig::authorities);
        return converter;
    }

    private static Collection<GrantedAuthority> authorities(Jwt token) {
        List<GrantedAuthority> authorities = new ArrayList<>();
        if (token.hasClaim("role")) {
            authorities.add(new SimpleGrantedAuthority("ROLE_" + token.getClaimAsString("role")));
        }
        if (token.hasClaim("scope")) {
            token.getClaimAsStringList("scope").forEach(
                    scope -> authorities.add(new SimpleGrantedAuthority("SCOPE_" + scope)));
        }
        return authorities;
    }
}
