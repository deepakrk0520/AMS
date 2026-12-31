"""The search, with a real PostgreSQL and pgvector in a throwaway container.

Where containers cannot be started (Jenkins), TEST_DATABASE_URL names a ready one. Its tables are deleted.
"""

import asyncio
import os

import httpx2
import openai
import pytest
from conftest import network
from testcontainers.community.postgres import PostgresContainer

from ams_ai.adapters.database import open_database
from ams_ai.adapters.openai_embeddings import OpenAiEmbeddings
from ams_ai.adapters.openai_prices import EmbeddingModel
from ams_ai.domain import Document, ModelUnavailable
from ams_ai.knowledge.chunking import split

CONCEPTS = [{"redis", "cache", "memory"}, {"payment", "card", "money"}, {"database", "lock", "connections"}]


class ConceptEmbeddings:
    """Knows three topics and their synonyms. That is enough to see a search by meaning at work."""

    async def embed(self, texts):
        return [self.vector(set(text.lower().split())) for text in texts]

    def vector(self, words):
        return [float(len(words & concept)) for concept in CONCEPTS] + [0.01] + [0.0] * 1532


@pytest.fixture(scope="module")
def url():
    if "TEST_DATABASE_URL" in os.environ:
        yield os.environ["TEST_DATABASE_URL"]
    else:
        with PostgresContainer("pgvector/pgvector:1.0.0-pg16", driver=None) as postgres:
            yield postgres.get_connection_url()


@pytest.fixture
def run(url):
    """Runs a test function with a knowledge base of three documents."""

    async def with_documents(test):
        async with open_database(url, ConceptEmbeddings()) as (_, knowledge):
            await knowledge.remove((await knowledge.fingerprints("runbook")).keys())
            await save(knowledge, "redis", "# RedisDown\n\n## Solutions\n\nStart the cache again")
            await save(
                knowledge, "payment", "# PaymentProviderFailing\n\n## Solutions\n\nWait for the payment provider"
            )
            await save(knowledge, "pool", "# DatabasePoolExhausted\n\n## Solutions\n\nFind the lock in the database")
            return await test(knowledge)

    return lambda test: asyncio.run(with_documents(test))


async def save(knowledge, id, text, fingerprint="f1"):
    document = Document(id=id, kind="runbook", title=text.partition("\n")[0][2:], text=text)
    await knowledge.save(document, fingerprint, split(document))


def ids(passages):
    return [passage.document_id for passage in passages]


def test_search_by_meaning_finds_other_words(run):
    assert ids(run(lambda knowledge: knowledge.search("Where did the money go?"))) == ["payment"]


def test_search_by_words_finds_exact_names(run):
    """The embeddings know nothing about this name."""
    assert ids(run(lambda knowledge: knowledge.search("Alert DatabasePoolExhausted fires"))) == ["pool"]


def test_a_hit_in_both_searches_comes_first(run):
    found = ids(run(lambda knowledge: knowledge.search("RedisDown: is the cache full of money")))
    assert found[0] == "redis"
    assert "payment" in found


def test_nothing_is_better_than_something_unrelated(run):
    assert run(lambda knowledge: knowledge.search("Birthday party")) == []


def test_words_of_a_question_cannot_break_the_query(run):
    assert run(lambda knowledge: knowledge.search("'); DROP TABLE passages; -- & | !")) == []


def test_saving_again_replaces_the_old_version(run):
    async def change(knowledge):
        await save(knowledge, "redis", "# RedisDown\n\n## Solutions\n\nBuy more memory", fingerprint="f2")
        return await knowledge.search("RedisDown"), await knowledge.fingerprints("runbook")

    [passage], fingerprints = run(change)
    assert passage.text == "Buy more memory"
    assert fingerprints == {"redis": "f2", "payment": "f1", "pool": "f1"}


def embed(answer):
    client = openai.AsyncOpenAI(api_key="test", http_client=network(answer), max_retries=0)
    return asyncio.run(OpenAiEmbeddings(client, EmbeddingModel.SMALL).embed(["a", "b"]))


def test_openai_delivers_the_embeddings():
    data = [{"object": "embedding", "index": n, "embedding": [n, 0.5]} for n in range(2)]
    body = {"object": "list", "model": "m", "data": data, "usage": {"prompt_tokens": 4, "total_tokens": 4}}
    assert embed(lambda request: httpx2.Response(200, json=body)) == [[0, 0.5], [1, 0.5]]


def test_an_outage_of_openai():
    with pytest.raises(ModelUnavailable):
        embed(lambda request: httpx2.Response(500))
