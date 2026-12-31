import asyncio
import hashlib
import logging
from collections.abc import Sequence

from ams_ai.domain import Document, KnowledgeBase, Unavailable
from ams_ai.knowledge.chunking import CHUNKING_VERSION, split
from ams_ai.knowledge.sources import Source

log = logging.getLogger(__name__)


class Ingestion:
    """Keeps the knowledge base equal to its sources. Only new and changed documents cost something."""

    def __init__(self, sources: Sequence[Source], knowledge: KnowledgeBase, embedding_model: str) -> None:
        self.sources = sources
        self.knowledge = knowledge
        self.version = f"{embedding_model}/{CHUNKING_VERSION}"

    async def run_forever(self, pause_seconds: float = 600) -> None:
        while True:
            for source in self.sources:
                try:
                    await self.update(source)
                except Unavailable as error:
                    log.warning("Knowledge is not updated: %s %s", type(error).__name__, error)
                except Exception:
                    # One bad source must not stop the others, and investigations work with older knowledge.
                    log.exception("Updating the knowledge base failed", extra={"kind": source.kind})
            await asyncio.sleep(pause_seconds)

    async def update(self, source: Source) -> None:
        documents = await source.documents()
        known = await self.knowledge.fingerprints(source.kind)
        changed = [document for document in documents if known.get(document.id) != self.fingerprint(document)]
        for document in changed:
            await self.knowledge.save(document, self.fingerprint(document), split(document))

        removed = known.keys() - {document.id for document in documents}
        await self.knowledge.remove(removed)
        if changed or removed:
            log.info("Knowledge updated", extra={"kind": source.kind, "changed": len(changed), "removed": len(removed)})

    def fingerprint(self, document: Document) -> str:
        """Changes with the text, and also with the embedding model and the way of cutting."""
        return hashlib.sha256(f"{self.version}\n{document.title}\n{document.text}".encode()).hexdigest()
