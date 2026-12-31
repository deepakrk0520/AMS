import time

import openai

from ams_ai.adapters.openai_prices import EmbeddingModel, embedding_cost
from ams_ai.domain import ModelUnavailable, Usage
from ams_ai.guardrails.redaction import redact
from ams_ai.metrics import Meter


class OpenAiEmbeddings:
    """Adapter for the port Embeddings.

    It uses OpenAI's library directly: LangChain's class does not tell how many tokens were used.
    """

    def __init__(self, client: openai.AsyncOpenAI, model: EmbeddingModel) -> None:
        self.client = client
        self.model = model
        self.meter = Meter("embedding", model)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        start = time.perf_counter()
        try:
            response = await self.client.embeddings.create(model=self.model, input=[redact(text) for text in texts])
        except openai.OpenAIError as error:
            self.meter.record("unavailable", start)
            raise ModelUnavailable(type(error).__name__) from error
        tokens = response.usage.prompt_tokens
        self.meter.record("answered", start, Usage(tokens, 0, embedding_cost(self.model, tokens)))
        return [item.embedding for item in response.data]
