"""A free model on this computer (Docker Model Runner, llama.cpp) instead of OpenAI. No text leaves the computer.

It speaks OpenAI's older protocol "chat completions", so LangChain's adapter and the error handling stay the same.
"""

from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.messages.ai import add_usage
from langchain_openai import ChatOpenAI

from ams_ai.adapters.openai_embeddings import OpenAiEmbeddings
from ams_ai.agents.middleware import Handler

DIMENSIONS = 1536  # of the vectors in schema.sql


class LocalChatModel(ChatOpenAI):
    def _get_request_payload(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """llama.cpp cannot handle long limits for texts. Pydantic still checks them when the answer arrives."""
        payload = super()._get_request_payload(*args, **kwargs)
        if "response_format" in payload:
            payload["response_format"] = without(payload["response_format"], "maxLength")
        return payload


def without(value: Any, name: str) -> Any:
    if isinstance(value, dict):
        return {key: without(item, name) for key, item in value.items() if key != name}
    if isinstance(value, list):
        return [without(item, name) for item in value]
    return value


def create_local_model(
    url: str, model: str, reasoning_effort: str, max_output_tokens: int, **options
) -> LocalChatModel:
    """The model thinks, or it does not: there are no levels. Without thinking it is several times faster."""
    return LocalChatModel(
        base_url=url,
        api_key="not-needed",
        model=model,
        max_tokens=max_output_tokens,
        use_responses_api=False,
        extra_body={"chat_template_kwargs": {"enable_thinking": reasoning_effort != "low"}},
        **{"timeout": 600, "max_retries": 1, **options},
    )


class FormAfterTools(AgentMiddleware):
    """llama.cpp cannot offer tools and demand a form in the same request.

    So the model works with its tools first. When it wants no more of them, it is asked again, only for the form.
    """

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        if not request.tools:
            return await handler(request)
        draft = (await handler(request.override(response_format=None))).result[0]
        if draft.tool_calls:
            return ModelResponse(result=[draft])
        response = await handler(request.override(tools=[]))
        answer = response.result[0]
        answer.usage_metadata = add_usage(draft.usage_metadata, answer.usage_metadata)
        return response


class LocalEmbeddings(OpenAiEmbeddings):
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """The local vectors are shorter. Zeros at the end do not change how similar two of them are."""
        return [vector + [0.0] * (DIMENSIONS - len(vector)) for vector in await super().embed(texts)]
