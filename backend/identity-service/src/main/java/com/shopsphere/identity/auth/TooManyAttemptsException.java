package com.shopsphere.identity.auth;

import org.springframework.http.HttpStatus;

import com.shopsphere.common.error.BusinessException;

/** Somebody is probably guessing a password (429). */
public final class TooManyAttemptsException extends BusinessException {

    public TooManyAttemptsException() {
        super(HttpStatus.TOO_MANY_REQUESTS, "Too many failed logins. Please try again in a minute");
    }
}
