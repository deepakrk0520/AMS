"""The language models AMS may use, and what they cost."""

from enum import StrEnum


class ModelName(StrEnum):
    LUNA = "gpt-6-luna"  # cheapest, for simple work
    SOL = "gpt-6.2-sol"  # balanced, the default
    ASTRA = "gpt-6.3-astra"  # strongest and most expensive


# US dollars per million tokens (input, output), from https://developers.openai.com/api/docs/pricing
# on 2026-12-31.
PRICES = {
    ModelName.LUNA: (0.10, 0.50),
    ModelName.SOL: (2.00, 10.00),
    ModelName.ASTRA: (8.00, 40.00),
}


def cost(model: ModelName, input_tokens: int, output_tokens: int) -> float:
    """At most this much: OpenAI charges less for input it has seen shortly before."""
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000
