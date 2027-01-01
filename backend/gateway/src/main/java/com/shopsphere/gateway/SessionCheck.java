package com.shopsphere.gateway;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;

/**
 * Refuses tokens from sessions that were ended. identity-service writes the lowest valid version to Redis when a
 * customer logs out. Without Redis a token stays valid until it expires, which is at most 15 minutes: better than a
 * shop where nobody is signed in.
 */
@Component
class SessionCheck implements OAuth2TokenValidator<Jwt> {

    private static final Logger log = LoggerFactory.getLogger(SessionCheck.class);
    private static final OAuth2Error ENDED = new OAuth2Error("invalid_token", "The session has ended", null);

    private final StringRedisTemplate redis;

    SessionCheck(StringRedisTemplate redis) {
        this.redis = redis;
    }

    @Override
    public OAuth2TokenValidatorResult validate(Jwt token) {
        return hasEnded(token) ? OAuth2TokenValidatorResult.failure(ENDED) : OAuth2TokenValidatorResult.success();
    }

    private boolean hasEnded(Jwt token) {
        try {
            String lowestVersion = redis.opsForValue().get("session-version:" + token.getSubject());
            return lowestVersion != null && token.<Number>getClaim("ver").longValue() < Long.parseLong(lowestVersion);
        } catch (DataAccessException ex) {
            log.warn("Ended sessions cannot be checked: {}", ex.getMessage());
            return false;
        }
    }
}
