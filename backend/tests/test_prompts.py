from pathlib import Path

import pytest

from app.langgraph.prompt_loader import (
    PromptLoader,
    PromptNotFoundError,
    PromptValidationError,
    prompt_loader,
)

# Dummy paths for testing without affecting real files
TEST_PROMPTS_DIR = Path(__file__).parent / "test_prompts"

@pytest.fixture(autouse=True)
def setup_test_prompts(monkeypatch):
    """Override PROMPTS_DIR to a temporary test directory."""
    monkeypatch.setattr(PromptLoader, "PROMPTS_DIR", TEST_PROMPTS_DIR)
    TEST_PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    # Cleanup
    for file in TEST_PROMPTS_DIR.iterdir():
        file.unlink()
    TEST_PROMPTS_DIR.rmdir()
    prompt_loader._load_yaml.cache_clear()

def test_load_valid_prompt():
    yaml_content = """
    name: test_valid
    version: '1.0'
    system: 'You are a bot.'
    user: 'Hello {{name}}!'
    """
    (TEST_PROMPTS_DIR / "test_valid.yaml").write_text(yaml_content)
    
    sys_prompt, usr_prompt = prompt_loader.get_prompt("test_valid", name="Alice")
    assert "You are a bot." in sys_prompt
    assert "Hello Alice!" in usr_prompt

def test_missing_file_raises_error():
    with pytest.raises(PromptNotFoundError):
        prompt_loader.get_prompt("non_existent_prompt")

def test_invalid_yaml_raises_error():
    yaml_content = """
    name: invalid
    version: '1.0'
    system: 'Missing quote
    user: 'Test'
    """
    (TEST_PROMPTS_DIR / "invalid.yaml").write_text(yaml_content)
    
    with pytest.raises(PromptValidationError, match="Invalid YAML"):
        prompt_loader.get_prompt("invalid")

def test_missing_required_fields():
    # Missing 'system'
    yaml_content = """
    name: test_missing
    version: '1.0'
    user: 'Hello'
    """
    (TEST_PROMPTS_DIR / "missing.yaml").write_text(yaml_content)
    
    with pytest.raises(PromptValidationError, match="missing required fields: system"):
        prompt_loader.get_prompt("missing")

def test_prompt_caching():
    yaml_content = """
    name: test_cache
    version: '1.0'
    system: 'Cached.'
    user: 'Test'
    """
    prompt_file = TEST_PROMPTS_DIR / "test_cache.yaml"
    prompt_file.write_text(yaml_content)
    
    # First load
    prompt_loader.get_prompt("test_cache")
    info = prompt_loader._load_yaml.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    
    # Second load
    prompt_loader.get_prompt("test_cache")
    info = prompt_loader._load_yaml.cache_info()
    assert info.misses == 1
    assert info.hits == 1
