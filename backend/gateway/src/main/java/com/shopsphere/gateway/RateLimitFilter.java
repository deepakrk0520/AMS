package com.shopsphere.gateway;

import java.io.IOException;
import java.time.Duration;
import java.time.Instant;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.web.filter.OncePerRequestFilter;

import com.shopsphere.common.error.ApiError;

/**
 * Counts the requests of each signed-in user, or of each address without a token, and refuses them for the rest of
 * the minute when there are too many. The counters are in Redis, so all instances of the gateway share them.
 */
class RateLimitFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(RateLimitFilter.class);

    private final StringRedisTemplate redis;
    private final ObjectMapper json;
    private final int requestsPerMinute;

    RateLimitFilter(StringRedisTemplate redis, ObjectMapper json, int requestsPerMinute) {
        this.redis = redis;
        this.json = json;
        this.requestsPerMinute = requestsPerMinute;
    }

    /** Health checks and metrics do not count. */
    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return !request.getRequestURI().startsWith("/api/") || request.getRequestURI().equals("/api/v1/health");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String caller = request.getRemoteUser() == null ? request.getRemoteAddr() : request.getRemoteUser();
        if (count(caller) > requestsPerMinute) {
            refuse(request, response);
        } else {
            chain.doFilter(request, response);
        }
    }

    private long count(String caller) {
        String key = "requests:%s:%d".formatted(caller, Instant.now().getEpochSecond() / 60);
        try {
            long count = redis.opsForValue().increment(key);
            if (count == 1) {
                redis.expire(key, Duration.ofMinutes(1));
            }
            return count;
        } catch (DataAccessException ex) {
            // Without Redis the shop stays open, without a limit.
            log.warn("Requests cannot be counted: {}", ex.getMessage());
            return 0;
        }
    }

    private void refuse(HttpServletRequest request, HttpServletResponse response) throws IOException {
        HttpStatus status = HttpStatus.TOO_MANY_REQUESTS;
        response.setStatus(status.value());
        response.setHeader(HttpHeaders.RETRY_AFTER, "60");
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        json.writeValue(response.getOutputStream(), new ApiError(Instant.now(), status.value(),
                status.getReasonPhrase(), "Too many requests. Please try again in a minute", request.getRequestURI()));
    }
}
