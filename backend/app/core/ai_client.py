import json
import logging
from abc import ABC, abstractmethod
from typing import TypeVar, Type, Any, Dict, Optional
from pydantic import BaseModel, ValidationError

from groq import AsyncGroq, APIError, APIConnectionError, RateLimitError, APITimeoutError
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

class AIClient(ABC):
    """
    Abstract interface for an AI client to decouple LLM providers 
    from application business logic.
    """
    
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        """
        Generates a standard text response.
        """
        pass

    @abstractmethod
    async def generate_structured(self, system_prompt: str, user_prompt: str, schema: Type[T], **kwargs) -> T:
        """
        Generates a structured response mapped to a Pydantic BaseModel.
        """
        pass

class GroqClient(AIClient):
    """
    Groq implementation of the AIClient with built-in retries, timeout, 
    and structured JSON parsing.
    """
    def __init__(self, api_key: str, default_model: str):
        if not api_key:
            logger.warning("Groq API key is missing. AI features will fail.")
        
        # We set a strict timeout of 30 seconds for the client
        self.client = AsyncGroq(api_key=api_key, timeout=30.0)
        self.default_model = default_model

    def _build_messages(self, system_prompt: str, user_prompt: str) -> list[Dict[str, str]]:
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

    # Retry on network errors or rate limits, up to 3 times, with exponential backoff (1s, 2s, 4s)
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=(retry_if_exception_type(APIConnectionError) | 
               retry_if_exception_type(RateLimitError) | 
               retry_if_exception_type(APITimeoutError)),
        reraise=True
    )
    async def generate(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        model = kwargs.get("model", self.default_model)
        temperature = kwargs.get("temperature", 0.0)
        
        logger.info(f"Generating unstructured response using {model}")
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=self._build_messages(system_prompt, user_prompt),
                temperature=temperature,
            )
            return response.choices[0].message.content or ""
        except APIError as e:
            logger.error(f"Groq API Error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in Groq generation: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=(retry_if_exception_type(APIConnectionError) | 
               retry_if_exception_type(RateLimitError) | 
               retry_if_exception_type(APITimeoutError) |
               retry_if_exception_type(ValueError) |
               retry_if_exception_type(ValidationError)), # Retry on JSON decode or schema failures
        reraise=True
    )
    async def generate_structured(self, system_prompt: str, user_prompt: str, schema: Type[T], **kwargs) -> T:
        model = kwargs.get("model", self.default_model)
        temperature = kwargs.get("temperature", 0.0)
        
        # Append instruction for structured JSON if not strictly present
        system_prompt += f"\n\nYou must return a valid JSON object matching this schema:\n{schema.model_json_schema()}"
        
        logger.info(f"Generating structured JSON using {model}")
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=self._build_messages(system_prompt, user_prompt),
                temperature=temperature,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content or "{}"
            
            # Parse into Pydantic model
            parsed_data = json.loads(content)
            return schema(**parsed_data)
        except (json.JSONDecodeError, ValueError, ValidationError) as e:
            logger.warning(f"Failed to parse LLM response into schema {schema.__name__}: {e}")
            logger.debug(f"Raw LLM Output: {content}")
            raise ValueError(f"Invalid structured response from LLM: {e}")
        except APIError as e:
            logger.error(f"Groq API Error during structured generation: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in Groq structured generation: {e}")
            raise
