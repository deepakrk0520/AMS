import json

import openai
from pydantic import BaseModel, ValidationError

from ams_ai.adapters.openai_prices import ModelName, cost
from ams_ai.domain import Answer, ModelUnavailable, UnusableAnswer, Usage
from ams_ai.prompts import Prompt


class OpenAiModel:
    """Adapter for the port LanguageModel. It also translates OpenAI's errors into those of the core.

    The library itself tries again, twice and with growing pauses, after a timeout, a rate limit or a
    server error.
    """

    def __init__(
        self, client: openai.AsyncOpenAI, model: ModelName, reasoning_effort: str, max_output_tokens: int
    ) -> None:
        self.client = client
        self.name = model
        self.reasoning_effort = reasoning_effort
        self.max_output_tokens = max_output_tokens

    async def ask[T: BaseModel](self, prompt: Prompt, data: str, answer_type: type[T]) -> Answer[T]:
        try:
            # The raw response lets us read the usage even when the answer itself cannot be used.
            raw = await self.client.responses.with_raw_response.parse(
                model=self.name,
                reasoning={"effort": self.reasoning_effort},
                max_output_tokens=self.max_output_tokens,
                instructions=prompt.text,
                input=data,
                text_format=answer_type,
                store=False,  # OpenAI does not keep the answer for later requests
            )
        except openai.BadRequestError as error:
            raise UnusableAnswer("OpenAI refuses the request") from error
        except openai.OpenAIError as error:
            raise ModelUnavailable(type(error).__name__) from error

        usage = self.read_usage(raw.content)
        try:
            response = raw.parse()
        except ValidationError as error:
            raise UnusableAnswer("The answer was cut off or has the wrong form", usage) from error
        if response.output_parsed is None:
            raise UnusableAnswer(f"No answer (status: {response.status})", usage)
        return Answer(response.output_parsed, usage)

    def read_usage(self, content: bytes) -> Usage:
        tokens = json.loads(content)["usage"]
        input_tokens, output_tokens = tokens["input_tokens"], tokens["output_tokens"]
        return Usage(input_tokens, output_tokens, cost(self.name, input_tokens, output_tokens))
