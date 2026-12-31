# P2-T08 - Business Validations and Exception Handling

## Goal

Every refused request gets the right status, one error shape and a message a
person can understand, without exposing internals.

## Error shape

Unchanged from P1-T05:

```json
{
  "timestamp": "2026-12-31T06:38:50.212582Z",
  "status": 409,
  "error": "Conflict",
  "message": "Only 1 of Scarce in stock",
  "path": "/api/v1/checkout"
}
```

The `X-Request-Id` response header links it to the logs.

## Status codes

| Status | Meaning | Raised by |
|---|---|---|
| 400 | Invalid input | Bean Validation, malformed JSON, an id that is not a UUID, an unknown sort field |
| 401 / 403 | Not signed in / wrong role | Spring Security (P1-T06) |
| 402 | Payment declined | `PaymentDeclinedException` |
| 404 | Not found, or not yours | `ResourceNotFoundException` |
| 409 | Clash with the current state | `ConflictException`, a database constraint, or a simultaneous change |
| 500 | Bug | Anything else; details only in the log |

## How it works

**Business exceptions** are one sealed family in `exception/`:

```java
public abstract sealed class BusinessException extends RuntimeException
        permits ResourceNotFoundException, ConflictException, PaymentDeclinedException
```

`GlobalExceptionHandler` maps them with a `switch` that has no `default`. Adding a
new kind without choosing its status does not compile.

**Three places check input, each once:**

| Where | What | Example |
|---|---|---|
| Request records | Shape of the input | `@NotBlank`, `@Min(1) @Max(99)`, `@DecimalMin("0.01")` |
| Services and entities | Rules that need data | Order status change, empty cart, available stock |
| Database | Rules that must hold under concurrency | Unique SKU, `quantity >= 0` |

Code does not repeat a check that an earlier layer made, so there are no null
checks in services. Uniqueness is left to the database alone: checking first
would still need the constraint, because two requests can arrive together.

**Messages without internals.** Malformed JSON, wrong types and constraint
violations have fixed texts. Spring's defaults would show Java class names.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest='ErrorResponseApiTest,GlobalExceptionHandlerTest'
```

## Notes

- The Phase 1 exceptions `InvalidCredentialsException` and
  `EmailAlreadyRegisteredException` keep their behaviour. The handler's repeated
  response code moved into one helper.
- A duplicate SKU or category name returns the general text `The request conflicts
  with existing data`; the constraint name is in the log.

## Out of scope

Translated messages and machine-readable error codes.
