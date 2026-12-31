# AI backend of AMS, the MCP server (docker-compose.yml starts it with another command), and their tests.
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
COPY ams_ai ./ams_ai
COPY ams_mcp ./ams_mcp
COPY ams_common ./ams_common
COPY runbooks ./runbooks
USER ams
EXPOSE 8001
CMD ["uvicorn", "--factory", "ams_ai.app:production_app", "--host", "0.0.0.0", "--port", "8001"]
