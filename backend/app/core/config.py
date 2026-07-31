from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "Pharma AI QMS"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://pharma_user:pharma_pass@localhost:5432/pharma_qms"

    # JWT
    # Generate a strong key with: python -c "import secrets; print(secrets.token_hex(32))"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # AI Configuration
    groq_api_key: str = ""
    groq_model_name: str = "llama-3.3-70b-versatile"

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    The @lru_cache ensures .env is read exactly once per process lifetime.
    """
    return Settings()
