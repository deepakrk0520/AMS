"""The second stage of the search, with a simulated model."""

import asyncio
import json

import httpx2
import pytest
from conftest import network, passage

from ams_ai.adapters.http_reranker import HttpReranker
from ams_ai.domain import ModelUnavailable
from ams_ai.knowledge.reranking import CANDIDATES, RerankedKnowledge


class FakeSearch:
    def __init__(self, *titles):
        self.found = [passage(title) for title in titles]
        self.limit = None

    async def search(self, text, limit=5):
        self.limit = limit
        return self.found


class FakeReranker:
    """Prefers the passage that contains the question."""

    async def score(self, question, texts):
        return [float(question in text) for text in texts]


class BrokenReranker:
    async def score(self, question, texts):
        raise ModelUnavailable("timeout")


def search(knowledge, reranker, question="Redis", limit=2):
    found = asyncio.run(RerankedKnowledge(knowledge, reranker).search(question, limit))
    return [one.title for one in found]


def test_the_best_passage_comes_first_even_if_the_search_had_it_last():
    knowledge = FakeSearch("Payments", "Database", "Redis")
    assert search(knowledge, FakeReranker()) == ["Redis", "Payments"]
    assert knowledge.limit == CANDIDATES


def test_an_outage_only_costs_the_better_order():
    assert search(FakeSearch("Payments", "Database", "Redis"), BrokenReranker()) == ["Payments", "Database"]


def test_without_candidates_the_model_is_not_asked():
    assert search(FakeSearch(), BrokenReranker()) == []


def rerank(answer):
    return asyncio.run(
        HttpReranker(network(answer), "http://local/rerank", "m").score("Mail ada@example.com", ["a", "b"])
    )


def test_the_scores_come_back_in_the_order_of_the_texts():
    sent = []

    def answer(request):
        sent.append(json.loads(request.content))
        results = [{"index": 1, "relevance_score": 0.9}, {"index": 0, "relevance_score": 0.1}]
        return httpx2.Response(200, json={"results": results, "usage": {"total_tokens": 7}})

    assert rerank(answer) == [0.1, 0.9]
    assert sent == [{"model": "m", "query": "Mail [email]", "documents": ["a", "b"]}]


def test_an_error_of_the_model_runner():
    with pytest.raises(ModelUnavailable):
        rerank(lambda request: httpx2.Response(500))
