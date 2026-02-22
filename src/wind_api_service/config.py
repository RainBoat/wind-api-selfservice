"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "WIND_API_"}

    host: str = "0.0.0.0"
    port: int = 18888
    log_level: str = "info"
    keepalive_interval: int = 60  # seconds, 0 to disable


settings = Settings()
