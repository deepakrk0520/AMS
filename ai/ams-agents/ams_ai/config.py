from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from ams_ai.adapters.openai_prices import EmbeddingModel, ModelName


class Settings(BaseSettings):
    """Read from environment variables with the prefix AI_, for example AI_MODEL.

    The two keys of OpenAI and AMS have no default on purpose: without them the service does not start.
    """

    model_config = SettingsConfigDict(env_prefix="AI_", hide_input_in_errors=True)

    openai_api_key: SecretStr = Field(min_length=1, validation_alias="OPENAI_API_KEY")
    model: ModelName = ModelName.SOL
    # How long the model thinks before it answers. More is better, slower and more expensive.
    reasoning_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    # The limit for one answer, thinking included.
    max_output_tokens: int = Field(16_000, gt=0)
    daily_budget_usd: float = Field(2, gt=0)

    ams_url: str = "http://localhost:8000"
    # The same key as in AMS, so it has no prefix of its own.
    ams_api_key: SecretStr = Field(min_length=32, validation_alias="AMS_AI_API_KEY")

    # Where the agents look for evidence.
    prometheus_url: str = "http://localhost:9090"
    loki_url: str = "http://localhost:3100"
    embedding_model: EmbeddingModel = EmbeddingModel.SMALL
    runbooks_path: Path = Path("runbooks")
    # The memory of running investigations and the knowledge base. It contains a password.
    database_url: SecretStr = SecretStr("postgresql://ams_ai:change-me@localhost:5434/ams_ai")

    # A new incident is left alone for a moment, because more alerts often follow the first.
    wait_seconds: int = Field(60, ge=0)
