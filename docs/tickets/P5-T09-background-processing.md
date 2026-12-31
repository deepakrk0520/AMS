# P5-T09 - Redis Integration and Background Processing

## Goal

Do regular and slow work outside of requests.

## How it works

```
Celery beat (clock) -> Redis (queue) -> Celery worker -> PostgreSQL
```

The container `ams-worker` contains both clock and worker. The tasks are in `ams/tasks.py`:

| Task | When | What |
|---|---|---|
| `check_all_services` | every minute | Starts one `check_service` for each health URL |
| `remind_about_open_incidents` | every minute | Announces critical incidents again that nobody has started on within 15 minutes |
| `delete_old_health_checks` | daily, 03:00 UTC | Deletes health checks older than 30 days |

A task is a normal function:

```python
@app.task
def check_service(id: str) -> None:
    ...

check_service.delay("...")   # hands it to the worker and continues at once
```

Redis also counts failed logins (P5-T03).

## Decisions

- **Own Redis, `ams-redis`.** The shop's Redis may be the thing that has failed.
- **Notifications are not a task.** Writing a few rows is fast, and in the transaction of the
  incident they cannot get lost.
- **The clock keeps its schedule in memory** (`--scheduler celery.beat:Scheduler`). With Celery's
  default, a file, the clock stopped at once when it ran inside the worker. The infrastructure test
  found this.
- **Tasks older than 50 seconds are dropped,** so nothing piles up after a pause.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_tasks.py
docker compose logs -f ams-worker     # shows each task as it runs
```

The infrastructure test checks that the real worker marks a service as `UP`.

## Known limits

- If the worker is off at 03:00 UTC, the cleanup waits until the next day.
- Run only one `ams-worker`. A second one would bring a second clock and run everything twice.
