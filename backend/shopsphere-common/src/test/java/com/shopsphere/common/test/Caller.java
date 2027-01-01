package com.shopsphere.common.test;

import java.security.interfaces.RSAPublicKey;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.UUID;

import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;

/** Somebody with a token, as Keycloak would sign it. */
public record Caller(UUID id, String token) {

    public static final String ISSUER = "http://localhost:8088/realms/shopsphere";

    public static Caller customer() {
        return person(UUID.randomUUID(), "CUSTOMER");
    }

    public static Caller admin() {
        return person(UUID.randomUUID(), "ADMIN");
    }

    public static Caller person(UUID id, String role) {
        return new Caller(id, sign(claims(id.toString()).claim("roles", List.of(role))
                .claim("email", id + "@example.com").claim("given_name", "Test").claim("family_name", "User")));
    }

    /** Another service, which may use the {@code /internal} endpoints. */
    public static Caller service() {
        return new Caller(null, sign(claims("order-service").claim("scope", "internal")));
    }

    public static JWTClaimsSet.Builder claims(String subject) {
        return new JWTClaimsSet.Builder().subject(subject).issuer(ISSUER).audience("shopsphere-api")
                .issueTime(new Date())
                .expirationTime(Date.from(Instant.now().plusSeconds(600)));
    }

    public static String sign(JWTClaimsSet.Builder claims) {
        try {
            SignedJWT token = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.RS256).build(), claims.build());
            token.sign(new RSASSASigner(TestEnvironment.KEYS.getPrivate()));
            return token.serialize();
        } catch (JOSEException ex) {
            throw new IllegalStateException(ex);
        }
    }

    static String publicKeys() {
        return new JWKSet(new RSAKey.Builder((RSAPublicKey) TestEnvironment.KEYS.getPublic()).build()).toString();
    }
}
