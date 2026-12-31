package com.shopsphere.api.exception;

/** Somebody is probably guessing a password (429). */
public final class TooManyAttemptsException extends BusinessException {

    public TooManyAttemptsException() {
        super("Too many failed logins. Please try again in a minute");
    }
}
