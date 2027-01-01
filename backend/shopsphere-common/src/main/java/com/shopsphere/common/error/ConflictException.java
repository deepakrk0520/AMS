package com.shopsphere.common.error;

import org.springframework.http.HttpStatus;

/** The request clashes with the current state: duplicate SKU, not enough stock, empty cart, ... (409). */
public class ConflictException extends BusinessException {

    public ConflictException(String message) {
        super(HttpStatus.CONFLICT, message);
    }
}
