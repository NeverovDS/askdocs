from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_JWT_SECRET = "dev-only-secret-at-least-32-bytes-long!"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASKDOCS_")

    env: str = "dev"
    debug: bool = False
    database_url: str = "postgresql+asyncpg://askdocs:askdocs@localhost:5433/askdocs"
    jwt_secret: str = _DEV_JWT_SECRET
    jwt_ttl_minutes: int = 60
    embedding_model: str = "text-embedding-3-small"
    celery_broker_url: str = "redis://localhost:6380/0"
    storage_dir: str = "storage"
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
    rate_limit_enabled: bool = True
    rate_limit_default: str = "120/minute"  # broad per-IP DoS guard on every endpoint
    rate_limit_login: str = "10/minute"
    rate_limit_register: str = "5/minute"
    embedding_provider: str = "fake"  # "fake" for local dev, "openai" for real vectors
    chat_provider: str = "fake"  # "fake" for local dev, "openai" for real answers
    chat_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    chunk_size: int = 400  # tokens per chunk
    chunk_overlap: int = 80
    embedding_batch_size: int = 100

    @model_validator(mode="after")
    def _require_real_secret_outside_dev(self) -> "Settings":
        if self.env != "dev" and self.jwt_secret == _DEV_JWT_SECRET:
            raise ValueError("ASKDOCS_JWT_SECRET must be set to a real value outside dev")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
