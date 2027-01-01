package com.shopsphere.common.error;

import jakarta.servlet.http.HttpServletRequest;

import org.hibernate.query.sqm.UnknownPathException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.InvalidDataAccessApiUsageException;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.data.mapping.PropertyReferenceException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Errors that only a service with a database can have. */
@RestControllerAdvice
@Order(Ordered.LOWEST_PRECEDENCE - 1)
class PersistenceExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(PersistenceExceptionHandler.class);

    /** A unique or foreign key constraint refused the change, for example a duplicate SKU. */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ApiError> handleConstraintViolation(DataIntegrityViolationException ex,
            HttpServletRequest request) {
        log.warn("Database constraint violated: {}", ex.getMostSpecificCause().getMessage());
        return GlobalExceptionHandler.respond(HttpStatus.CONFLICT, "The request conflicts with existing data",
                request);
    }

    @ExceptionHandler(OptimisticLockingFailureException.class)
    public ResponseEntity<ApiError> handleConcurrentChange(HttpServletRequest request) {
        return GlobalExceptionHandler.respond(HttpStatus.CONFLICT,
                "The resource was changed by another request, please retry", request);
    }

    /** {@code ?sort=} names an unknown field, in a query derived from a repository method name. */
    @ExceptionHandler(PropertyReferenceException.class)
    public ResponseEntity<ApiError> handleUnknownSortField(HttpServletRequest request) {
        return GlobalExceptionHandler.respond(HttpStatus.BAD_REQUEST, "Unknown sort field", request);
    }

    /** The same mistake in a {@code @Query} method arrives wrapped in this more general exception. */
    @ExceptionHandler(InvalidDataAccessApiUsageException.class)
    public ResponseEntity<ApiError> handleInvalidQuery(InvalidDataAccessApiUsageException ex,
            HttpServletRequest request) {
        boolean oddCharacters = ex.getMessage().startsWith("Sort expression");
        return ex.contains(UnknownPathException.class) || oddCharacters
                ? handleUnknownSortField(request)
                : GlobalExceptionHandler.unexpected(ex, request);
    }
}
