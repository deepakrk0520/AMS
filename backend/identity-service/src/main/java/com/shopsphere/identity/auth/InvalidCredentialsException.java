package com.shopsphere.identity.auth;

import org.springframework.http.HttpStatus;

import com.shopsphere.common.error.BusinessException;

/** Login failed (401). The message deliberately does not say why. */
public class InvalidCredentialsException extends BusinessException {

    public InvalidCredentialsException() {
        super(HttpStatus.UNAUTHORIZED, "Invalid credentials");
    }
}
