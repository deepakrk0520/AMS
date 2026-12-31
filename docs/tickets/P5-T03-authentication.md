# P5-T03 - User Authentication and Authorization

## Goal

Only known people and programs get in, each with the rights they need.

## Roles

| Role | May |
|---|---|
| `VIEWER` | read services, incidents and the own notifications |
| `OPERATOR` | also create and work on incidents, start health checks |
| `ADMIN` | also manage users and services, read the audit log |

Programs do not have a user. They use a fixed key:

| Program | Sends | Reaches |
|---|---|---|
| Alertmanager | `Authorization: Bearer <AMS_ALERT_WEBHOOK_TOKEN>` | only `/alerts/webhook` |
| AI backend | `X-API-Key: <AMS_AI_API_KEY>` | only `/ai/...` |

## APIs

| Method | Path | Who |
|---|---|---|
| POST | `/auth/login` | everyone |
| GET | `/auth/me` | signed in |
| GET, POST | `/users` | ADMIN |
| PATCH | `/users/{id}` (role, active) | ADMIN |

## How it works

- Nobody can register. The first admin is created on the command line and creates the others:

  ```bash
  docker compose exec ams-api python -m ams.create_admin you@example.com "Your Name"
  ```

- Login gives a signed token (JWT) that lasts 30 minutes.
- An endpoint names the role it needs by a parameter type: `operator: Operator` or
  `admin: Admin`. See `security.py`.
- The user is read from the database for each request. A blocked user is locked out at once,
  even with a valid token.
- Passwords have at least 12 characters and are stored as Argon2 hashes.
- After five wrong passwords, an email address is blocked for one minute. Redis counts them.

## Decisions

- **AMS users are separate from shop users.** A shop admin has no access to AMS.
- **Admins cannot change their own role or access,** so the last admin cannot lock AMS by
  mistake.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_users.py
```

## Known limits

- No password change or reset, and no renewal of tokens.
- Somebody who knows an email address can keep it blocked with wrong passwords.

## Later changes

Phase 15 added a logout on the server ([P15-T01](P15-T01-security-review.md)).
