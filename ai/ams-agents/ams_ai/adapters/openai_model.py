import openai
from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.structured_output import StructuredOutputValidationError
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from ams_ai.adapters.openai_prices import ModelName, cost
from ams_ai.agents.middleware import Handler
from ams_ai.domain import ModelUnavailable, UnusableAnswer, Usage


def create_chat_model(
    api_key: str, model: ModelName, reasoning_effort: str, max_output_tokens: int, **options
) -> ChatOpenAI:
    """LangChain's adapter for OpenAI.

    The library itself tries again, twice and with growing pauses, after a timeout, a rate limit or a
    server error.
    """
    return ChatOpenAI(
        api_key=api_key,
        model=model,
        reasoning={"effort": reasoning_effort},
        max_tokens=max_output_tokens,
        use_responses_api=True,
        store=False,  # OpenAI does not keep the conversation ...
        include=["reasoning.encrypted_content"],  # ... so we send the model's thoughts back to it, encrypted
        **{"timeout": 180, "max_retries": 2, **options},
    )


class OpenAiErrors(AgentMiddleware):
    """Translates OpenAI's and LangChain's errors into those of the core."""

    def __init__(self, model: ModelName) -> None:
        super().__init__()
        self.model = model

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        try:
            response = await handler(request)
        except StructuredOutputValidationError as error:
            raise UnusableAnswer("The answer has the wrong form", self.usage_of(error.ai_message)) from error
        except openai.BadRequestError as error:
            raise UnusableAnswer("OpenAI refuses the request") from error
        except openai.OpenAIError as error:
            raise ModelUnavailable(type(error).__name__) from error

        answer = response.result[0]
        if not answer.tool_calls and response.structured_response is None:
            status = answer.response_metadata.get("status")
            raise UnusableAnswer(f"No usable answer (status: {status})", self.usage_of(answer))
        return response

    def usage_of(self, answer: AIMessage) -> Usage:
        tokens = answer.usage_metadata
        input_tokens, output_tokens = tokens["input_tokens"], tokens["output_tokens"]
        return Usage(input_tokens, output_tokens, cost(self.model, input_tokens, output_tokens))
