package com.shopsphere.common.error;

import java.time.Instant;
import java.util.stream.Collectors;

import jakarta.servlet.http.HttpServletRequest;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.TypeMismatchException;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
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

/**
 * Maps Spring MVC exceptions (400, 404, 405, ...), broken business rules and any unexpected exception to the
 * common {@link ApiError} body. It comes last, so that a service can handle its own exceptions first.
 */
@RestControllerAdvice
@Order(Ordered.LOWEST_PRECEDENCE)
class GlobalExceptionHandler extends ResponseEntityExceptionHandler {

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

    /** The customer gets the message. The log gets the cause, which names the other service that did not answer. */
    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ApiError> handleBusinessRule(BusinessException ex, HttpServletRequest request) {
        Throwable reason = ex.getCause() == null ? ex : ex.getCause();
        log.warn("{}: {}", ex.getClass().getSimpleName(), reason.getMessage());
        return respond(ex.getStatus(), ex.getMessage(), request);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiError> handleUnexpected(Exception ex, HttpServletRequest request) {
        return unexpected(ex, request);
    }

    static ResponseEntity<ApiError> unexpected(Exception ex, HttpServletRequest request) {
        log.error("Unhandled exception on {}", request.getRequestURI(), ex);
        return respond(HttpStatus.INTERNAL_SERVER_ERROR, "An unexpected error occurred", request);
    }

    static ResponseEntity<ApiError> respond(HttpStatus status, String message, HttpServletRequest request) {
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
