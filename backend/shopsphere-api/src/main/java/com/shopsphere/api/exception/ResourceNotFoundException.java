package com.shopsphere.api.exception;

/** The resource does not exist, or does not belong to the caller (404). */
public final class ResourceNotFoundException extends BusinessException {

    public ResourceNotFoundException(String resource, Object id) {
        super("%s %s was not found".formatted(resource, id));
    }
}
