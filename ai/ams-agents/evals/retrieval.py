"""Measures whether the search finds the right document, separately from the agents.

    uv run --env-file ../../.env python -m evals.retrieval     # costs less than one cent
    uv run python -m evals.retrieval --only-words              # free, needs no key

Uses a throwaway database, so Docker has to run.
"""

import argparse
import asyncio
import json
from pathlib import Path

from openai import AsyncOpenAI
from testcontainers.community.postgres import PostgresContainer

from ams_ai.adapters.database import open_database
from ams_ai.adapters.knowledge_base import PostgresKnowledge
from ams_ai.adapters.openai_embeddings import OpenAiEmbeddings
from ams_ai.adapters.openai_prices import EmbeddingModel
from ams_ai.domain import Embeddings
from ams_ai.knowledge.ingestion import Ingestion
from ams_ai.knowledge.sources import Runbooks

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))
PASSAGES = 5  # as many as an investigation asks for


class NoEmbeddings:
    """Fills the table when only the search by words is measured."""

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * 1535 for _ in texts]


async def ranks(knowledge: PostgresKnowledge, by_meaning: bool, by_words: bool) -> list[int | None]:
    """For each question: at which place is the right document? None: not found."""
    found = []
    for question in QUESTIONS:
        [embedding] = await knowledge.embeddings.embed([question["question"]]) if by_meaning else [None]
        text = question["question"] if by_words else ""
        documents = [passage.document_id for passage in await knowledge.search_with(embedding, text, PASSAGES)]
        expected = question["expected"]
        found.append(documents.index(expected) + 1 if expected in documents else None)
    return found


def report(name: str, found: list[int | None]) -> None:
    first = sum(rank == 1 for rank in found) / len(found)
    any_place = sum(rank is not None for rank in found) / len(found)
    reciprocal = sum(1 / rank for rank in found if rank) / len(found)
    print(f"{name:<12} first place {first:4.0%}   among {PASSAGES} {any_place:4.0%}   MRR {reciprocal:.2f}")
    for question, rank in zip(QUESTIONS, found, strict=True):
        if rank is None:
            print(f"    not found: {question['question']}")


async def evaluate(url: str, embeddings: Embeddings, only_words: bool) -> None:
    async with open_database(url, embeddings) as (_, knowledge):
        await Ingestion([], knowledge, "evaluation").update(Runbooks(Path("runbooks")))
        report("words", await ranks(knowledge, by_meaning=False, by_words=True))
        if not only_words:
            report("meaning", await ranks(knowledge, by_meaning=True, by_words=False))
            report("both", await ranks(knowledge, by_meaning=True, by_words=True))


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the search in the knowledge base.")
    parser.add_argument("--only-words", action="store_true", help="without embeddings, needs no key")
    only_words = parser.parse_args().only_words
    embeddings = NoEmbeddings() if only_words else OpenAiEmbeddings(AsyncOpenAI(), EmbeddingModel.SMALL)
    with PostgresContainer("pgvector/pgvector:1.0.0-pg16", driver=None) as postgres:
        asyncio.run(evaluate(postgres.get_connection_url(), embeddings, only_words))


if __name__ == "__main__":
    main()
