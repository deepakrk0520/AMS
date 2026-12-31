from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from ams_ai.domain import Action, Diagnosis, Finding, Plan, PossibleCause, Risk


def serializer() -> JsonPlusSerializer:
    """Only these classes of ours may be created from stored data, so nobody can smuggle in others."""
    return JsonPlusSerializer(allowed_msgpack_modules=[Action, Diagnosis, Finding, Plan, PossibleCause, Risk])


@asynccontextmanager
async def postgres_memory(url: str) -> AsyncIterator[AsyncPostgresSaver]:
    """Keeps the state of running investigations in PostgreSQL. Creates its tables when they are missing."""
    options = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}  # required by LangGraph
    async with AsyncConnectionPool(url, kwargs=options, max_size=5, timeout=10) as pool:
        saver = AsyncPostgresSaver(pool, serde=serializer())
        await saver.setup()
        yield saver
