"""The second stage of the search. The first stage finds many passages fast, this one sorts them carefully."""

import logging
from collections.abc import Collection

from ams_ai.domain import Document, KnowledgeBase, ModelUnavailable, Passage, Reranker

log = logging.getLogger(__name__)

CANDIDATES = 20


class RerankedKnowledge:
    """A knowledge base with a better order (Decorator).

    The search compares a question with vectors and words that were computed before the question was known. A reranker
    reads the question and the passage together. That is more exact, but too slow for the whole knowledge base.
    """

    def __init__(self, knowledge: KnowledgeBase, reranker: Reranker) -> None:
        self.knowledge = knowledge
        self.reranker = reranker

    async def search(self, text: str, limit: int = 5) -> list[Passage]:
        candidates = await self.knowledge.search(text, CANDIDATES)
        if not candidates:
            return []
        try:
            scores = await self.reranker.score(text, [f"{one.title}\n{one.section}\n{one.text}" for one in candidates])
        except ModelUnavailable as error:
            log.warning("Without the reranker the search keeps its own order", extra={"reason": str(error)})
            return candidates[:limit]
        best = sorted(zip(scores, candidates, strict=True), key=lambda pair: pair[0], reverse=True)
        return [passage for _, passage in best[:limit]]

    async def fingerprints(self, kind: str) -> dict[str, str]:
        return await self.knowledge.fingerprints(kind)

    async def save(self, document: Document, fingerprint: str, passages: list[Passage]) -> None:
        await self.knowledge.save(document, fingerprint, passages)

    async def remove(self, document_ids: Collection[str]) -> None:
        await self.knowledge.remove(document_ids)
