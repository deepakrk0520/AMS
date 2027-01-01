from collections.abc import Collection
from pathlib import Path

from psycopg_pool import AsyncConnectionPool

from ams_ai.domain import Document, Embeddings, Passage
from ams_ai.tracing import start_span

SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

# Passages below this similarity have nothing to do with the question. To be tuned with evals/retrieval.py.
MIN_SIMILARITY = 0.25

# Two searches, one by meaning and one by words. Each gives its hits a rank, and the ranks are added up
# (Reciprocal Rank Fusion): a passage that is good in both lists wins. 60 is the usual constant; it keeps
# the first rank from counting too much.
SEARCH = """
WITH question AS (
    SELECT %(embedding)s::vector AS embedding,
           -- "a & b" becomes "a | b": one common word is enough
           replace(plainto_tsquery('english', %(text)s)::text, '&', '|')::tsquery AS words
),
nearest AS (
    SELECT id, embedding <=> (SELECT embedding FROM question) AS distance
    FROM passages ORDER BY distance LIMIT 20
),
by_meaning AS (
    SELECT id, row_number() OVER (ORDER BY distance) AS rank
    FROM nearest WHERE distance <= 1 - %(min_similarity)s
),
by_words AS (
    SELECT passages.id, row_number() OVER (ORDER BY ts_rank_cd(passages.words, question.words) DESC) AS rank
    FROM passages, question WHERE passages.words @@ question.words
    ORDER BY rank LIMIT 20
),
hits AS (
    SELECT id, sum(1.0 / (60 + rank)) AS score
    FROM (SELECT * FROM by_meaning UNION ALL SELECT * FROM by_words) AS both_lists GROUP BY id
)
SELECT document_id, title, section, text
FROM hits JOIN passages USING (id) JOIN documents ON documents.id = document_id
ORDER BY score DESC, passages.id LIMIT %(limit)s
"""


class PostgresKnowledge:
    """Adapter for the port KnowledgeBase: PostgreSQL with pgvector."""

    def __init__(self, pool: AsyncConnectionPool, embeddings: Embeddings) -> None:
        self.pool = pool
        self.embeddings = embeddings

    async def create_tables(self) -> None:
        async with self.pool.connection() as connection:
            await connection.execute(SCHEMA, prepare=False)  # several statements at once

    async def search(self, text: str, limit: int = 5) -> list[Passage]:
        with start_span("retrieval", "knowledge", {"gen_ai.retrieval.top_k": limit}) as span:
            [embedding] = await self.embeddings.embed([text])
            found = await self.search_with(embedding, text, limit)
            span.set_attribute("ams.retrieval.passages", [f"{one.title} / {one.section}" for one in found])
            return found

    async def search_with(self, embedding: list[float] | None, text: str, limit: int) -> list[Passage]:
        """Without an embedding it searches only by words, without a text only by meaning."""
        values = {
            "embedding": embedding and str(embedding),
            "text": text,
            "min_similarity": MIN_SIMILARITY,
            "limit": limit,
        }
        async with self.pool.connection() as connection:
            rows = await (await connection.execute(SEARCH, values)).fetchall()
        return [Passage(**row) for row in rows]

    async def fingerprints(self, kind: str) -> dict[str, str]:
        async with self.pool.connection() as connection:
            rows = await connection.execute("SELECT id, fingerprint FROM documents WHERE kind = %s", [kind])
            return {row["id"]: row["fingerprint"] async for row in rows}

    async def save(self, document: Document, fingerprint: str, passages: list[Passage]) -> None:
        """Replaces the document as a whole: a search finds either the old or the new version."""
        # The title is part of the meaning. "Start it again" alone does not say what to start.
        texts = [f"{passage.title}\n{passage.section}\n{passage.text}" for passage in passages]
        embeddings = await self.embeddings.embed(texts)
        async with self.pool.connection() as connection, connection.transaction():
            await connection.execute("DELETE FROM documents WHERE id = %s", [document.id])
            await connection.execute(
                "INSERT INTO documents (id, kind, title, fingerprint) VALUES (%s, %s, %s, %s)",
                [document.id, document.kind, document.title, fingerprint],
            )
            for passage, text, embedding in zip(passages, texts, embeddings, strict=True):
                await connection.execute(
                    """INSERT INTO passages (document_id, section, text, embedding, words)
                       VALUES (%s, %s, %s, %s, to_tsvector('english', %s))""",
                    [document.id, passage.section, passage.text, str(embedding), text],
                )

    async def remove(self, document_ids: Collection[str]) -> None:
        async with self.pool.connection() as connection:
            await connection.execute("DELETE FROM documents WHERE id = ANY(%s)", [list(document_ids)])
