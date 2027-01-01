package com.shopsphere.common.error;

import org.springframework.http.HttpStatus;

/** The resource does not exist, or does not belong to the caller (404). */
public class ResourceNotFoundException extends BusinessException {

    public ResourceNotFoundException(String resource, Object id) {
        super(HttpStatus.NOT_FOUND, "%s %s was not found".formatted(resource, id));
    }
}
