# P10-T05 - Database Diagnostic Tools

## Goal

Find out why the database is slow, without being able to change anything.

| Tool | Answers |
|---|---|
| `database_connections` | Who has how many connections, and what do they do? |
| `database_transactions` | Which transactions have been open the longest? |
| `database_blockers` | Who waits for a lock, and who holds it? |
| `database_tables` | How large are the tables, how many dead rows do they have, when were they cleaned up? |

## No SQL from the model

A tool `run_sql(query)` would be more flexible. It would also let the model, or a text in a log that tricks it, read every customer. So each tool asks one fixed
question.

## Several layers of protection (Defense in Depth)

| Layer | Protects against |
|---|---|
| Fixed questions | Reading other data |
| User `ams_mcp` with rights only for the three views and the statistics | A mistake in the server |
| Read-only transactions | Changes |
| 5 seconds per question, 5 connections | Making a slow database even slower |
| Values in statements are replaced by `?` | Personal data in the statements of others |

`infrastructure/docker/create-mcp-user.sh` creates the user. In Docker Compose, a small container runs it before the server starts.

## Good to know

These tools show **the present**, not the time of the incident. The agents are told to say so. Measurements over time come from Prometheus.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_shop_database.py
```

The test uses a real PostgreSQL, the real migrations, and a real lock.

## Known limits

- In a real environment, the tools should ask a read replica for the business numbers.
- The Jenkins test image does not contain the migrations, so these tests run only on a computer with the whole repository. The full-system test
  checks the rights as well.
