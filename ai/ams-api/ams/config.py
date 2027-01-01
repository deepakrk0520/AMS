from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables with the prefix AMS_, for example AMS_JWT_SECRET.

    The secrets have no default on purpose: without them the application does not start.
    """

    model_config = SettingsConfigDict(env_prefix="AMS_", hide_input_in_errors=True)

    database_url: str = "postgresql+psycopg://ams:change-me@localhost:5433/ams"
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 30

    # Alertmanager and the AI backend are programs, so they identify themselves with a fixed key.
    alert_webhook_token: str = Field(min_length=32)
    ai_api_key: str = Field(min_length=32)

    # --- Other systems (Phase 11). An empty value switches the connection off.
    public_url: str = "http://localhost:8089"  # of the AMS pages, for links in messages

    # Other monitoring systems send it with their events.
    monitoring_token: str = Field("", pattern="^$|^.{32,}$")

    servicenow_url: str = ""  # for example https://dev12345.service-now.com
    servicenow_client_id: str = ""
    servicenow_client_secret: str = ""
    # Every company has its own list of these.
    servicenow_close_code: str = "Solution provided"

    # The address of a Slack "incoming webhook". Whoever knows it can write to the channel, so it is a secret.
    chat_webhook_url: str = ""

    webhook_url: str = ""
    webhook_secret: str = Field("", pattern="^$|^whsec_[A-Za-z0-9+/=]{32,}$")

    # --- Automated remediation (Phase 13). Switched off: people do everything themselves.
    remediation_enabled: bool = False
    executor_url: str = "http://localhost:8003"
    executor_key: str = Field("", pattern="^$|^.{32,}$")
    # The services that AMS may change. The executor has a list of its own.
    remediation_targets: list[str] = [
        "gateway",
        "customer-service",
        "catalog-service",
        "inventory-service",
        "cart-service",
        "order-service",
        "payment-service",
        "shopsphere-web",
        "keycloak",
    ]

    @model_validator(mode="after")
    def credentials_are_complete(self) -> Self:
        """A forgotten secret should stop the start, and not the first message during an incident."""
        if self.servicenow_url and not (self.servicenow_client_id and self.servicenow_client_secret):
            raise ValueError("AMS_SERVICENOW_URL needs AMS_SERVICENOW_CLIENT_ID and AMS_SERVICENOW_CLIENT_SECRET")
        if self.webhook_url and not self.webhook_secret:
            raise ValueError("AMS_WEBHOOK_URL needs AMS_WEBHOOK_SECRET")
        if self.remediation_enabled and not self.executor_key:
            raise ValueError("AMS_REMEDIATION_ENABLED needs AMS_EXECUTOR_KEY")
        return self


settings = Settings()
