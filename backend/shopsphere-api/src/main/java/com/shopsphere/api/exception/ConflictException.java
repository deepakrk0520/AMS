package com.shopsphere.api.exception;

/** The request clashes with the current state: duplicate SKU, not enough stock, empty cart, ... (409). */
public final class ConflictException extends BusinessException {

    public ConflictException(String message) {
        super(message);
    }
}
