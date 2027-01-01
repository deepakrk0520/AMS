"""Measures whether the search finds the right document, separately from the agents.

    uv run --env-file ../../.env python -m evals.retrieval     # costs less than one cent
    uv run python -m evals.retrieval --only-words              # free, needs no key
    uv run python -m evals.retrieval --local                   # free, with a model on this computer
    uv run python -m evals.retrieval --local --reranker MODEL  # also measures the second stage

Uses a throwaway database, so Docker has to run.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

import httpx2
from openai import AsyncOpenAI
from testcontainers.community.postgres import PostgresContainer

from ams_ai.adapters.database import open_database
from ams_ai.adapters.http_reranker import HttpReranker
from ams_ai.adapters.knowledge_base import PostgresKnowledge
from ams_ai.adapters.local_model import LocalEmbeddings
from ams_ai.adapters.openai_embeddings import OpenAiEmbeddings
from ams_ai.adapters.openai_prices import EmbeddingModel
from ams_ai.domain import Embeddings, Passage, Reranker
from ams_ai.knowledge.ingestion import Ingestion
from ams_ai.knowledge.reranking import RerankedKnowledge
from ams_ai.knowledge.sources import Runbooks

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))
GOAL_WORDS = 0.75  # mean reciprocal rank (MRR): 1 means that the right document always comes first
GOAL_BOTH = 0.85  # not measured yet, because it needs an OpenAI key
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
        found.append(place(question, await knowledge.search_with(embedding, text, PASSAGES)))
    return found


def report(name: str, found: list[int | None]) -> float:
    first = sum(rank == 1 for rank in found) / len(found)
    any_place = sum(rank is not None for rank in found) / len(found)
    reciprocal = sum(1 / rank for rank in found if rank) / len(found)
    print(f"{name:<12} first place {first:4.0%}   among {PASSAGES} {any_place:4.0%}   MRR {reciprocal:.2f}")
    for question, rank in zip(QUESTIONS, found, strict=True):
        if rank is None:
            print(f"    not found: {question['question']}")
    return reciprocal


async def reranked(knowledge: PostgresKnowledge, reranker: Reranker) -> list[int | None]:
    search = RerankedKnowledge(knowledge, reranker)
    return [place(question, await search.search(question["question"], PASSAGES)) for question in QUESTIONS]


def place(question: dict[str, str], passages: list[Passage]) -> int | None:
    documents, expected = [passage.document_id for passage in passages], question["expected"]
    return documents.index(expected) + 1 if expected in documents else None


async def evaluate(url: str, embeddings: Embeddings, only_words: bool, reranker: Reranker | None) -> bool:
    """Good enough? The goal is a little below today's result, so only a real loss counts."""
    async with open_database(url, embeddings) as (_, knowledge, _):
        await Ingestion([], knowledge, "evaluation").update(Runbooks(Path("runbooks")))
        words = report("words", await ranks(knowledge, by_meaning=False, by_words=True))
        if only_words:
            return words >= GOAL_WORDS
        report("meaning", await ranks(knowledge, by_meaning=True, by_words=False))
        both = report("both", await ranks(knowledge, by_meaning=True, by_words=True))
        if reranker:
            both = report("reranked", await reranked(knowledge, reranker))
        return both >= GOAL_BOTH


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the search in the knowledge base.")
    parser.add_argument("--only-words", action="store_true", help="without embeddings, needs no key")
    parser.add_argument("--local", action="store_true", help="with ai/embeddinggemma in Docker Model Runner")
    parser.add_argument("--reranker", help="the name of a model in Docker Model Runner that sorts the results")
    options = parser.parse_args()
    only_words = options.only_words
    if only_words:
        embeddings = NoEmbeddings()
    elif options.local:
        client = AsyncOpenAI(base_url="http://localhost:12434/engines/v1", api_key="not-needed")
        embeddings = LocalEmbeddings(client, EmbeddingModel.LOCAL)
    else:
        embeddings = OpenAiEmbeddings(AsyncOpenAI(), EmbeddingModel.SMALL)
    reranker = None
    if options.reranker:
        http = httpx2.AsyncClient(timeout=60)
        reranker = HttpReranker(http, "http://localhost:12434/engines/rerank", options.reranker)
    if url := os.environ.get("TEST_DATABASE_URL"):  # in Jenkins
        good_enough = asyncio.run(evaluate(url, embeddings, only_words, reranker))
    else:
        with PostgresContainer("pgvector/pgvector:1.0.0-pg16", driver=None) as postgres:
            good_enough = asyncio.run(evaluate(postgres.get_connection_url(), embeddings, only_words, reranker))
    sys.exit(0 if good_enough else 1)


if __name__ == "__main__":
    main()
