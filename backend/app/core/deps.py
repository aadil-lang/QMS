from functools import lru_cache
from app.core.config import get_settings
from app.core.ai_client import AIClient, GroqClient

@lru_cache()
def get_ai_client() -> AIClient:
    """
    Dependency to provide a singleton instance of the AIClient.
    Returns the Groq implementation configured from settings.
    """
    settings = get_settings()
    return GroqClient(
        api_key=settings.groq_api_key,
        default_model=settings.groq_model_name
    )
