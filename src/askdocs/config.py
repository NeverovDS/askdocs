from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASKDOCS_")

    app_name: str = "askdocs"
    env: str = "dev"
    debug: bool = False
    database_url: str = "postgresql+asyncpg://askdocs:askdocs@localhost:5433/askdocs"
    jwt_secret: str = "dev-only-secret-at-least-32-bytes-long!"
    jwt_ttl_minutes: int = 60
    embedding_model: str = "text-embedding-3-small"
    celery_broker_url: str = "redis://localhost:6380/0"
    celery_result_backend: str = "redis://localhost:6380/1"
    storage_dir: str = "storage"
    embedding_provider: str = "fake"  # "fake" for local dev, "openai" for real vectors
    openai_api_key: str = ""
    chunk_size: int = 400  # tokens per chunk
    chunk_overlap: int = 80
    embedding_batch_size: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
