package com.shopsphere.api.exception;

import java.time.Instant;
import java.util.stream.Collectors;

import jakarta.servlet.http.HttpServletRequest;

import org.hibernate.query.sqm.UnknownPathException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.TypeMismatchException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.InvalidDataAccessApiUsageException;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.data.mapping.PropertyReferenceException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.ServletWebRequest;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.method.annotation.HandlerMethodValidationException;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;

import com.shopsphere.api.auth.EmailAlreadyRegisteredException;
import com.shopsphere.api.auth.InvalidCredentialsException;

/**
 * Maps Spring MVC exceptions (400, 404, 405, ...), broken business rules (402, 404, 409, 429, 503)
 * and any unexpected exception to the common {@link ApiError} body.
 */
@RestControllerAdvice
public class GlobalExceptionHandler extends ResponseEntityExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @Override
    protected ResponseEntity<Object> handleExceptionInternal(Exception ex, Object body, HttpHeaders headers,
            HttpStatusCode statusCode, WebRequest request) {
        HttpStatus status = HttpStatus.valueOf(statusCode.value());
        return ResponseEntity.status(status).headers(headers).body(toApiError(status, ex.getMessage(), request));
    }

    /** Reports only field names and constraint messages; never rejected values (e.g. passwords). */
    @Override
    protected ResponseEntity<Object> handleMethodArgumentNotValid(MethodArgumentNotValidException ex,
            HttpHeaders headers, HttpStatusCode statusCode, WebRequest request) {
        String message = "Validation failed: " + ex.getBindingResult().getFieldErrors().stream()
                .map(e -> e.getField() + " " + e.getDefaultMessage())
                .sorted().collect(Collectors.joining("; "));
        return ResponseEntity.badRequest().body(toApiError(HttpStatus.BAD_REQUEST, message, request));
    }

    /** Invalid headers and request parameters, reported in the same style as invalid bodies. */
    @Override
    protected ResponseEntity<Object> handleHandlerMethodValidationException(HandlerMethodValidationException ex,
            HttpHeaders headers, HttpStatusCode statusCode, WebRequest request) {
        String message = "Validation failed: " + ex.getParameterValidationResults().stream()
                .flatMap(result -> result.getResolvableErrors().stream()
                        .map(e -> result.getMethodParameter().getParameterName() + " " + e.getDefaultMessage()))
                .sorted().collect(Collectors.joining("; "));
        return ResponseEntity.badRequest().body(toApiError(HttpStatus.BAD_REQUEST, message, request));
    }

    /** The default message would expose Java class names. */
    @Override
    protected ResponseEntity<Object> handleHttpMessageNotReadable(HttpMessageNotReadableException ex,
            HttpHeaders headers, HttpStatusCode statusCode, WebRequest request) {
        return ResponseEntity.badRequest()
                .body(toApiError(HttpStatus.BAD_REQUEST, "Request body is missing or malformed", request));
    }

    /** For example an id that is not a UUID. */
    @Override
    protected ResponseEntity<Object> handleTypeMismatch(TypeMismatchException ex, HttpHeaders headers,
            HttpStatusCode statusCode, WebRequest request) {
        return ResponseEntity.badRequest().body(toApiError(HttpStatus.BAD_REQUEST,
                "Invalid value for '%s'".formatted(ex.getPropertyName()), request));
    }

    @ExceptionHandler(InvalidCredentialsException.class)
    public ResponseEntity<ApiError> handleInvalidCredentials(InvalidCredentialsException ex,
            HttpServletRequest request) {
        return respond(HttpStatus.UNAUTHORIZED, ex.getMessage(), request);
    }

    @ExceptionHandler(EmailAlreadyRegisteredException.class)
    public ResponseEntity<ApiError> handleDuplicateEmail(EmailAlreadyRegisteredException ex,
            HttpServletRequest request) {
        return respond(HttpStatus.CONFLICT, ex.getMessage(), request);
    }

    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ApiError> handleBusinessRule(BusinessException ex, HttpServletRequest request) {
        HttpStatus status = switch (ex) {
            case ResourceNotFoundException notFound -> HttpStatus.NOT_FOUND;
            case ConflictException conflict -> HttpStatus.CONFLICT;
            case PaymentDeclinedException declined -> HttpStatus.PAYMENT_REQUIRED;
            case PaymentUnavailableException unavailable -> HttpStatus.SERVICE_UNAVAILABLE;
            case TooManyAttemptsException tooMany -> HttpStatus.TOO_MANY_REQUESTS;
        };
        log.warn("{}: {}", ex.getClass().getSimpleName(), ex.getMessage());
        return respond(status, ex.getMessage(), request);
    }

    /** A unique or foreign key constraint refused the change, for example a duplicate SKU. */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ApiError> handleConstraintViolation(DataIntegrityViolationException ex,
            HttpServletRequest request) {
        log.warn("Database constraint violated: {}", ex.getMostSpecificCause().getMessage());
        return respond(HttpStatus.CONFLICT, "The request conflicts with existing data", request);
    }

    @ExceptionHandler(OptimisticLockingFailureException.class)
    public ResponseEntity<ApiError> handleConcurrentChange(OptimisticLockingFailureException ex,
            HttpServletRequest request) {
        return respond(HttpStatus.CONFLICT, "The resource was changed by another request, please retry", request);
    }

    /** {@code ?sort=} names an unknown field, in a query derived from a repository method name. */
    @ExceptionHandler(PropertyReferenceException.class)
    public ResponseEntity<ApiError> handleUnknownSortField(HttpServletRequest request) {
        return respond(HttpStatus.BAD_REQUEST, "Unknown sort field", request);
    }

    /** The same mistake in a {@code @Query} method arrives wrapped in this more general exception. */
    @ExceptionHandler(InvalidDataAccessApiUsageException.class)
    public ResponseEntity<ApiError> handleInvalidQuery(InvalidDataAccessApiUsageException ex,
            HttpServletRequest request) {
        boolean oddCharacters = ex.getMessage().startsWith("Sort expression");
        return ex.contains(UnknownPathException.class) || oddCharacters
                ? handleUnknownSortField(request)
                : handleUnexpected(ex, request);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiError> handleUnexpected(Exception ex, HttpServletRequest request) {
        log.error("Unhandled exception on {}", request.getRequestURI(), ex);
        return respond(HttpStatus.INTERNAL_SERVER_ERROR, "An unexpected error occurred", request);
    }

    private static ResponseEntity<ApiError> respond(HttpStatus status, String message, HttpServletRequest request) {
        return ResponseEntity.status(status).body(new ApiError(Instant.now(), status.value(),
                status.getReasonPhrase(), message, request.getRequestURI()));
    }

    private ApiError toApiError(HttpStatus status, String message, WebRequest request) {
        String path = request instanceof ServletWebRequest servletRequest
                ? servletRequest.getRequest().getRequestURI()
                : null;
        return new ApiError(Instant.now(), status.value(), status.getReasonPhrase(), message, path);
    }
}
