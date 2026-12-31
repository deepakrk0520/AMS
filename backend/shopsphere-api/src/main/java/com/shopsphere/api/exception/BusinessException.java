package com.shopsphere.api.exception;

/**
 * A request that is well-formed but breaks a business rule. The hierarchy is sealed, so
 * {@link GlobalExceptionHandler} must map every kind to an HTTP status or the build fails.
 */
public abstract sealed class BusinessException extends RuntimeException
        permits ResourceNotFoundException, ConflictException, PaymentDeclinedException,
        PaymentUnavailableException, TooManyAttemptsException {

    protected BusinessException(String message) {
        super(message);
    }
}
