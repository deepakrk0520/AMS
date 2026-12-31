"""The language models AMS may use, and what they cost."""

from enum import StrEnum


class ModelName(StrEnum):
    LUNA = "gpt-6-luna"  # cheapest, for simple work
    SOL = "gpt-6.2-sol"  # balanced, the default
    ASTRA = "gpt-6.3-astra"  # strongest and most expensive
    LOCAL = "ai/qwen3.5:9b"  # free, runs on this computer. See local_model.py


# US dollars per million tokens (input, output), from https://developers.openai.com/api/docs/pricing
# on 2026-12-31.
PRICES = {
    ModelName.LUNA: (0.10, 0.50),
    ModelName.SOL: (2.00, 10.00),
    ModelName.ASTRA: (8.00, 40.00),
    ModelName.LOCAL: (0, 0),
}


def cost(model: ModelName, input_tokens: int, output_tokens: int) -> float:
    """At most this much: OpenAI charges less for input it has seen shortly before."""
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


class EmbeddingModel(StrEnum):
    """Turns text into a vector. Another model may need another number of dimensions in schema.sql."""

    SMALL = "text-embedding-3-small"  # 1536 dimensions
    LOCAL = "ai/embeddinggemma"  # free, runs on this computer


# US dollars per million tokens, same page and day as above.
EMBEDDING_PRICES = {EmbeddingModel.SMALL: 0.02, EmbeddingModel.LOCAL: 0}


def embedding_cost(model: EmbeddingModel, tokens: int) -> float:
    return tokens * EMBEDDING_PRICES[model] / 1_000_000
