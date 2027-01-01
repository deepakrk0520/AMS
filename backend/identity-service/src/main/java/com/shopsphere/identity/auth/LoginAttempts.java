package com.shopsphere.identity.auth;

import java.time.Duration;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

/**
 * Counts failed logins for each email address, to slow down password guessing. The counters are in
 * Redis, so they are shared by all instances of the API. Without Redis, logins stay possible and
 * unlimited: a cache outage must not lock everybody out.
 */
@Component
public class LoginAttempts {

    private static final Logger log = LoggerFactory.getLogger(LoginAttempts.class);
    private static final int MAX_FAILURES = 5;
    private static final Duration LOCK_TIME = Duration.ofMinutes(1);

    private final StringRedisTemplate redis;

    LoginAttempts(StringRedisTemplate redis) {
        this.redis = redis;
    }

    public boolean isBlocked(String email) {
        try {
            String failures = redis.opsForValue().get(key(email));
            return failures != null && Integer.parseInt(failures) >= MAX_FAILURES;
        } catch (DataAccessException ex) {
            log.warn("Failed logins cannot be checked: {}", ex.getMessage());
            return false;
        }
    }

    public void recordFailure(String email) {
        try {
            redis.opsForValue().increment(key(email));
            redis.expire(key(email), LOCK_TIME);
        } catch (DataAccessException ex) {
            log.warn("Failed login cannot be counted: {}", ex.getMessage());
        }
    }

    public void reset(String email) {
        try {
            redis.delete(key(email));
        } catch (DataAccessException ex) {
            log.warn("Failed logins cannot be reset: {}", ex.getMessage());
        }
    }

    private static String key(String email) {
        return "failed-logins:" + email;
    }
}
