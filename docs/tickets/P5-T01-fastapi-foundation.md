# P5-T01 - Python Project Setup and FastAPI Foundation

## Goal

A small, clean base for the backend of AMS, separate from ShopSphere (ADR-003).

## Delivered

- Project `ai/ams-api` with Python 3.15 and FastAPI.
- Settings from environment variables, health endpoint, generated API documentation.
- Fixed versions of all libraries, automatic code style.

## How it works

**uv** manages Python itself and all libraries. `pyproject.toml` lists what the project
needs, `uv.lock` records the exact versions. It plays the role of Maven.

**FastAPI** turns functions into endpoints:

```python
@router.get("/{id}", response_model=ServiceOut)
def get_service(session: SessionDep, id: uuid.UUID):
    return get_or_404(session, Service, id)
```

The types do the work. FastAPI converts and checks `id`, passes in a database session
(like dependency injection in Spring), and converts the result to `ServiceOut`.

**Settings** are in `config.py`. All variables start with `AMS_`. Secrets have no default, so
AMS does not start without them.

**Errors** use FastAPI's standard form: `{"detail": "..."}`. Wrong input gives status 422 with
the name of each wrong field.

## Decisions

- **Python 3.15**, the newest version. Every library here, and LangChain, LangGraph and the
  OpenAI library for later phases, can be installed on it.
- **Normal functions instead of `async`.** They are easier to read, FastAPI runs them in
  parallel anyway, and the background worker can use the same code.
- **One folder per topic.** See the [README](../../ai/ams-api/README.md).

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_app.py
```

## Out of scope

Agents and language models (from Phase 7), and the AMS web pages (Phase 6). `ai/ams-agents` and
`ai/ams-common` stay empty.

## Later changes

- **Errors:** services raise `NotFound` or `Conflict` and know nothing about HTTP. `main.py` turns them into 404
  and 409.
- **Observability** (`observability.py`): one JSON log line per request, an id in the header `X-Request-Id`,
  and the metric `ams_http_request_seconds` at `/metrics`, which Prometheus reads.
