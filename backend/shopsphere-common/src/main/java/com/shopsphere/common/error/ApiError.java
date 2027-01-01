package com.shopsphere.common.error;

import java.time.Instant;

/** Standard error body returned by all API endpoints. */
public record ApiError(Instant timestamp, int status, String error, String message, String path) {
}
