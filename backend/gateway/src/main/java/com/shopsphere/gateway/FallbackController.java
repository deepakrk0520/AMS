package com.shopsphere.gateway;

import java.time.Instant;

import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cloud.gateway.server.mvc.common.MvcUtils;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.RequestAttribute;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.common.error.ApiError;

/** The answer when a service cannot be reached, or when its circuit breaker is open. */
@RestController
class FallbackController {

    private static final Logger log = LoggerFactory.getLogger(FallbackController.class);

    @RequestMapping("/unavailable")
    @ResponseStatus(HttpStatus.SERVICE_UNAVAILABLE)
    ApiError unavailable(@RequestAttribute(RequestDispatcher.FORWARD_REQUEST_URI) String path,
            HttpServletRequest request) {
        Object cause = request.getAttribute(MvcUtils.CIRCUITBREAKER_EXECUTION_EXCEPTION_ATTR);
        log.warn("No answer for {}: {}", path, String.valueOf(cause)); // without the long stack trace
        HttpStatus status = HttpStatus.SERVICE_UNAVAILABLE;
        return new ApiError(Instant.now(), status.value(), status.getReasonPhrase(),
                "This is not possible right now. Please try again in a few minutes", path);
    }
}
