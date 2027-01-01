import time

import httpx2

from ams_ai.domain import ModelUnavailable, Usage
from ams_ai.guardrails.redaction import redact
from ams_ai.metrics import Meter
from ams_ai.tracing import start_span


class HttpReranker:
    """Adapter for the port Reranker. llama.cpp, vLLM and several cloud services speak this protocol."""

    def __init__(self, http: httpx2.AsyncClient, url: str, model: str) -> None:
        self.http = http
        self.url = url
        self.model = model
        self.meter = Meter("reranking", model)

    async def score(self, question: str, texts: list[str]) -> list[float]:
        body = {"model": self.model, "query": redact(question), "documents": [redact(text) for text in texts]}
        start = time.perf_counter()
        with start_span("rerank", self.model, {"gen_ai.request.model": self.model}) as span:
            try:
                response = await self.http.post(self.url, json=body)
                response.raise_for_status()
            except httpx2.HTTPError as error:
                self.meter.record("unavailable", start)
                raise ModelUnavailable(type(error).__name__) from error
            answer = response.json()
            self.meter.record("answered", start, Usage(answer["usage"]["total_tokens"], 0, 0))
            score_of = {result["index"]: result["relevance_score"] for result in answer["results"]}
            scores = [score_of[index] for index in range(len(texts))]
            span.set_attribute("ams.rerank.scores", scores)
            return scores
