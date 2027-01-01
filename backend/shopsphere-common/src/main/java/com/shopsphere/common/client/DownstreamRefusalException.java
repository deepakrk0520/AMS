package com.shopsphere.common.client;

import org.springframework.http.HttpStatus;

import com.shopsphere.common.error.BusinessException;

/** Another service said no, for a reason that the customer should see: not enough stock, card declined, ... */
public class DownstreamRefusalException extends BusinessException {

    public DownstreamRefusalException(HttpStatus status, String message) {
        super(status, message);
    }
}
