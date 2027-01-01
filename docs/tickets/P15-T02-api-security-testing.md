# P15-T02 - API Security Testing

## Idea

A list of endpoints in a test becomes old: somebody adds an endpoint and forgets the test. So the tests ask the **application** for its endpoints. A new endpoint is tested from the first day.

| | Shop (`ApiSecurityTest`) | AMS (`test_api_security.py`) |
|---|---|---|
| Where the list comes from | Spring's `RequestMappingHandlerMapping` | The OpenAPI document |
| Without a token | 401 everywhere, except for a short list of public ones | the same |
| With too few rights | 403 on each `/admin` endpoint | 403 for viewers on everything that changes data |
| Data of others | 404 for the order, address or cart of another customer | not needed: all users see all incidents |
| Special keys | | The key of the AI opens only `/ai/` |

**Why 404 and not 403 for data of others?** 403 would say: this order exists.

## A bug that the tests found

`?sort=price;drop table products` gave an error 500. No SQL was executed, because Spring Data checks the text. But an error 500 opens an alert, and each attacker looks closer at an address that answers with 500. Now it is a 400.

## Mapping to the OWASP API Security Top 10 (2023)

| Risk | Protection | Tested |
|---|---|---|
| 1 Access to objects of others | Every query contains the customer | yes |
| 2 Broken authentication | Logout, limit for logins, BCrypt | yes |
| 3 Access to single properties | Records for input and output, never entities | yes |
| 4 Unlimited consumption | Page size at most 100, limits for text, budget for the AI | partly: no general limit per address |
| 5 Access to functions | Roles in one place | yes, every endpoint |
| 6 Sensitive business flows | No protection against bots that buy everything | no |
| 7 Requests to addresses of an attacker (SSRF) | No endpoint takes an address | not needed |
| 8 Wrong configuration | Only a few actuator endpoints, no stack traces | yes |
| 9 Forgotten endpoints | One version, the list comes from the application | yes |
| 10 Trust in other APIs | Answers are validated, timeouts, circuit breaker | yes, in the tests of the adapters |

## Verify

```bash
cd backend && ./mvnw test -Dtest=EndpointRulesTest -Dsurefire.failIfNoSpecifiedTests=false
cd ai/ams-api && uv run pytest tests/test_api_security.py
```
