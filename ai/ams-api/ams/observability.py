"""Logs as JSON for Loki, numbers for Prometheus, and one id per request that connects them."""

import json
import logging
import time
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Histogram, generate_latest

log = logging.getLogger("ams.access")

REQUESTS = Histogram("ams_http_request_seconds", "Duration of HTTP requests", ["method", "route", "status"])

# What every log record has. Everything else was passed with extra={...}.
STANDARD_FIELDS = vars(logging.makeLogRecord({})).keys() | {"message", "asctime", "color_message", "taskName"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry |= {name: value for name, value in vars(record).items() if name not in STANDARD_FIELDS}
        if record.exc_info:
            entry["stack_trace"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn").handlers.clear()  # its messages take the same way as ours
    logging.getLogger("uvicorn").propagate = True
    logging.getLogger("uvicorn.access").disabled = True  # observe() below knows more


def add_observability(app: FastAPI) -> None:
    configure_logging()

    @app.middleware("http")
    async def observe(request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        start = time.perf_counter()
        status = 500  # stays like this when the request ends with an unexpected error
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-Id"] = request_id
            return response
        finally:
            seconds = time.perf_counter() - start
            # The route "/incidents/{id}" and not the path, or every incident would become a metric.
            route = getattr(request.scope.get("route"), "path", "unknown")
            REQUESTS.labels(request.method, route, status).observe(seconds)
            log.info(
                "%s %s %s",
                request.method,
                request.url.path,
                status,
                extra={"request_id": request_id, "status": status, "duration_ms": round(seconds * 1000)},
            )

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
