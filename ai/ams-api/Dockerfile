# API, background worker and tests of AMS use this file (P5-T10).
FROM python:3.15-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

# docker build --target test
FROM base AS test
RUN uv sync --locked
COPY . .
CMD ["pytest", "-p", "no:cacheprovider"]

FROM base
RUN useradd --system --uid 10001 ams
COPY alembic.ini ./
COPY migrations ./migrations
COPY ams ./ams
COPY ams_executor ./ams_executor
USER ams
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn ams.main:app --host 0.0.0.0 --port 8000"]
