package com.shopsphere.common.error;

import org.springframework.http.HttpStatus;

/** Somebody we depend on did not answer, so nobody knows whether the work was done (503). Trying again later can help. */
public class ServiceUnavailableException extends BusinessException {

    public ServiceUnavailableException(String message, Throwable cause) {
        super(HttpStatus.SERVICE_UNAVAILABLE, message);
        initCause(cause);
    }
}
