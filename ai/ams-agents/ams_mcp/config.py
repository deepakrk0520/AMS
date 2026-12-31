from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables with the prefix MCP_, for example MCP_LOKI_URL."""

    model_config = SettingsConfigDict(env_prefix="MCP_", hide_input_in_errors=True)

    # Clients send it with every request. The AI backend uses the same variable.
    api_key: SecretStr = Field(min_length=32, validation_alias="AMS_MCP_API_KEY")
    # Names under which clients reach this server. Others are refused, as a protection against DNS rebinding.
    allowed_hosts: list[str] = ["localhost:*", "127.0.0.1:*", "ams-mcp:*"]

    prometheus_url: str = "http://localhost:9090"
    loki_url: str = "http://localhost:3100"
    # On AWS: the beginning of the names of the log groups. If it is set, logs come from CloudWatch and not from Loki.
    cloudwatch_log_group: str = ""
    database_url: SecretStr = SecretStr("postgresql://ams_mcp:change-me@localhost:5432/shopsphere")
