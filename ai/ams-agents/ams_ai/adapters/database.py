from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from ams_ai.adapters.knowledge_base import PostgresKnowledge
from ams_ai.adapters.postgres_ledger import PostgresLedger
from ams_ai.domain import (
    Action,
    ActionKind,
    Diagnosis,
    Embeddings,
    Finding,
    OpenQuestion,
    Passage,
    Plan,
    PossibleCause,
    Risk,
    Specialist,
)


def serializer() -> JsonPlusSerializer:
    """Only these classes of ours may be created from stored data, so nobody can smuggle in others."""
    classes = [Action, ActionKind, Diagnosis, Finding, OpenQuestion, Passage, Plan, PossibleCause, Risk, Specialist]
    return JsonPlusSerializer(allowed_msgpack_modules=classes)


@asynccontextmanager
async def open_database(
    url: str, embeddings: Embeddings
) -> AsyncIterator[tuple[AsyncPostgresSaver, PostgresKnowledge, PostgresLedger]]:
    """The memory of running investigations, the knowledge base and the costs. Creates missing tables."""
    options = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}  # required by LangGraph
    async with AsyncConnectionPool(url, kwargs=options, max_size=5, timeout=10) as pool:
        memory = AsyncPostgresSaver(pool, serde=serializer())
        await memory.setup()
        knowledge = PostgresKnowledge(pool, embeddings)
        await knowledge.create_tables()
        yield memory, knowledge, PostgresLedger(pool)
