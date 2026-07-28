from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "Pharma AI QMS"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    # Format: postgresql+asyncpg://user:password@host:port/dbname
    database_url: str = "postgresql+asyncpg://pharma_user:pharma_pass@localhost:5432/pharma_qms"

    model_config = {
        "env_file": ".env",
        "extra": "ignore",   # ignore unknown env vars — prevents startup errors
    }


@lru_cache()
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    The @lru_cache ensures .env is read exactly once per process lifetime.
    """
    return Settings()
