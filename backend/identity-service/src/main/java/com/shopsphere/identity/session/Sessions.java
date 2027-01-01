package com.shopsphere.identity.session;

import java.time.Duration;
import java.util.UUID;

import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.identity.token.TokenProperties;
import com.shopsphere.identity.user.User;

/**
 * Ends the sessions of a user before the tokens expire. Every token contains a version. This class raises the
 * version of the user and writes it to Redis, where the gateway compares it. After the lifetime of a token the
 * entry disappears by itself, because all older tokens have expired by then.
 */
@Component
public class Sessions {

    private final StringRedisTemplate redis;
    private final Duration tokenLifetime;

    Sessions(StringRedisTemplate redis, TokenProperties tokens) {
        this.redis = redis;
        this.tokenLifetime = tokens.expiration();
    }

    public void end(User user) {
        user.raiseTokenVersion();
        try {
            redis.opsForValue().set(key(user.getId()), String.valueOf(user.getTokenVersion()), tokenLifetime);
        } catch (DataAccessException ex) {
            // Nobody may believe that the sessions have ended when they have not.
            throw new ServiceUnavailableException("Sessions cannot be ended right now. Please try again", ex);
        }
    }

    /** The gateway reads the same key. */
    private static String key(UUID userId) {
        return "session-version:" + userId;
    }
}
