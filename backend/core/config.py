from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-based configuration."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    log_level: str = "INFO"
    allowed_origins: str = ""

    # SecretStr keeps the key out of logs, reprs and tracebacks.
    youtube_api_key: SecretStr = SecretStr("")
    youtube_base_url: str = "https://www.googleapis.com/youtube/v3"
    hacker_news_base_url: str = "https://hn.algolia.com/api/v1"
    source_timeout_s: float = 8.0

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
