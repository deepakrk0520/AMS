# P2-T02 - Customer Management

## Goal

Customers maintain their own profile and addresses; admins can find and disable
customers.

## Delivered

- Profile with a phone number, and an address book.
- Admin search, details and enable/disable.
- Migration `V5__add_customer_profile.sql` (`users.phone`, table `addresses`).

## API (under `/api/v1`)

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET / PUT | `/customers/me` | signed in | Read or update own profile |
| GET / POST | `/customers/me/addresses` | signed in | List or add addresses |
| PUT / DELETE | `/customers/me/addresses/{id}` | signed in | Change or remove an address |
| GET | `/admin/customers?search=` | ADMIN | Customers; `search` matches name or email |
| GET | `/admin/customers/{id}` | ADMIN | One customer |
| PATCH | `/admin/customers/{id}/status` | ADMIN | `{"enabled": false}` blocks login |

Address request (`line2` is optional):

```json
{ "line1": "1 Main Street", "city": "Pune", "state": "MH", "postalCode": "411001", "country": "India" }
```

## Business rules

- "Me" is always the email in the JWT. No customer id is accepted from the
  client, so one customer cannot address another one's data.
- Another customer's address is a 404, the same as an address that does not
  exist, so nothing is revealed.
- The email cannot be changed, because it identifies the user in the token.
- Admin accounts do not show up as customers.

## How it works

Code: `customer/`, plus `updateProfile`, `setEnabled` and `phone` on `user/User`.

- **A customer is a `users` row with role `CUSTOMER`.** Registration (P1-T06)
  already creates it, so there is no second table to keep in step.
- **`PostalAddress` is an `@Embeddable` record.** The address book and orders
  both store it, and it is also the request body, because it is a plain value
  with its own validation rules.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest=CustomerApiTest
```

`CustomerApiTest` covers the profile, the address book, isolation between
customers, admin search and disable, and 403 for customers on admin routes.

## Known limits

None. Since Phase 15, a disabled customer is locked out at once: the API reads the user from the database in each
request ([P15-T01](P15-T01-security-review.md)).

## Out of scope

Changing the email or password, a default address, and account deletion.
