package com.shopsphere.common.error;

import org.springframework.http.HttpStatus;

/**
 * A request that is well-formed but breaks a business rule. Each kind knows its HTTP status, so a service can add
 * its own kinds without a change here.
 */
public abstract class BusinessException extends RuntimeException {

    private final HttpStatus status;

    protected BusinessException(HttpStatus status, String message) {
        super(message);
        this.status = status;
    }

    public HttpStatus getStatus() {
        return status;
    }
}
