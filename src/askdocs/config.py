from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASKDOCS_")

    app_name: str = "askdocs"
    env: str = "dev"
    debug: bool = False
    database_url: str = "postgresql+asyncpg://askdocs:askdocs@localhost:5433/askdocs"


@lru_cache
def get_settings() -> Settings:
    return Settings()
