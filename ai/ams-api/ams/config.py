from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables with the prefix AMS_, for example AMS_JWT_SECRET.

    The secrets have no default on purpose: without them the application does not start.
    """

    model_config = SettingsConfigDict(env_prefix="AMS_")

    database_url: str = "postgresql+psycopg://ams:change-me@localhost:5433/ams"
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 30

    # Alertmanager and the AI backend are programs, so they identify themselves with a fixed key.
    alert_webhook_token: str = Field(min_length=32)
    ai_api_key: str = Field(min_length=32)


settings = Settings()
