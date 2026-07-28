import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from functools import lru_cache

class PromptNotFoundError(Exception):
    """Raised when a requested prompt file does not exist."""
    pass

class PromptValidationError(Exception):
    """Raised when a prompt file is missing required fields."""
    pass

class PromptLoader:
    """
    Loads, validates, caches, and renders YAML-based LLM prompts.
    """
    
    # Directory where YAML prompts are stored
    PROMPTS_DIR = Path(__file__).parent / "prompts"
    
    # Required fields in the YAML schema
    REQUIRED_FIELDS = {"name", "version", "system", "user"}

    @classmethod
    @lru_cache(maxsize=32)
    def _load_yaml(cls, prompt_name: str) -> Dict[str, Any]:
        """Loads and caches the raw YAML dictionary."""
        file_path = cls.PROMPTS_DIR / f"{prompt_name}.yaml"
        
        if not file_path.exists():
            raise PromptNotFoundError(f"Prompt file not found: {file_path}")
            
        with open(file_path, 'r', encoding='utf-8') as f:
            try:
                data = yaml.safe_load(f)
            except yaml.YAMLError as e:
                raise PromptValidationError(f"Invalid YAML in {prompt_name}.yaml: {e}")
                
        if not data:
            raise PromptValidationError(f"Prompt file is empty: {prompt_name}.yaml")
            
        # Validate required fields
        missing_fields = cls.REQUIRED_FIELDS - set(data.keys())
        if missing_fields:
            raise PromptValidationError(
                f"Prompt '{prompt_name}' is missing required fields: {', '.join(missing_fields)}"
            )
            
        return data

    @classmethod
    def get_prompt(cls, prompt_name: str, **kwargs) -> str:
        """
        Loads the prompt, combines system and user prompts, 
        and renders any {{placeholders}} using the provided kwargs.
        """
        data = cls._load_yaml(prompt_name)
        
        system_prompt = data.get("system", "")
        user_prompt = data.get("user", "")
        
        # Combine system and user (if both exist, separated by double newline)
        combined = []
        if system_prompt:
            combined.append(system_prompt.strip())
        if user_prompt:
            combined.append(user_prompt.strip())
            
        final_prompt = "\n\n".join(combined)
        
        # Render placeholders
        for key, value in kwargs.items():
            placeholder = f"{{{{{key}}}}}"
            final_prompt = final_prompt.replace(placeholder, str(value))
            
        return final_prompt

prompt_loader = PromptLoader()
