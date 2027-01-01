package com.shopsphere.identity.token;

import java.time.Instant;

import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Component;

import com.shopsphere.common.security.SecurityProperties;
import com.shopsphere.identity.user.User;

/** Signs the tokens of people. They contain all that the other services need to know about the person. */
@Component
public class TokenIssuer {

    private final JwtEncoder encoder;
    private final TokenProperties properties;
    private final String issuer;

    TokenIssuer(JwtEncoder encoder, TokenProperties properties, SecurityProperties security) {
        this.encoder = encoder;
        this.properties = properties;
        this.issuer = security.issuer();
    }

    public String issue(User user) {
        Instant now = Instant.now();
        JwtClaimsSet claims = JwtClaimsSet.builder()
                .issuer(issuer)
                .subject(user.getId().toString())
                .issuedAt(now)
                .expiresAt(now.plus(properties.expiration()))
                .claim("role", user.getRole().name())
                .claim("ver", user.getTokenVersion())
                .build();
        JwsHeader header = JwsHeader.with(SignatureAlgorithm.RS256).build();
        return encoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
    }
}
