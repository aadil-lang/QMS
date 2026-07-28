# Prompt Management System

This directory contains the production-ready YAML prompts used by the LangGraph AI pipeline.

## Why YAML?
Externalizing prompts into YAML files separates LLM engineering from application logic. This allows data scientists or prompt engineers to iterate on prompts, test variations, and adjust system messages without needing to alter Python code.

## YAML Schema
Every prompt must adhere to the following schema to be successfully parsed by the `PromptLoader`:

```yaml
name: prompt_name
version: "1.0"
description: Brief description of what this prompt achieves.
model:
  temperature: 0
  max_tokens: 8192

# Required: The system prompt (instruction to the AI)
system: |
  You are an AI assistant...

# Required: The user prompt containing placeholders
user: |
  Analyze the following data:
  {{data}}

expected_output: string or json
metadata:
  tags: ["example"]
```

## How `PromptLoader` Works
The `PromptLoader` (`backend/app/langgraph/prompt_loader.py`) is responsible for:
1. **Loading and Validating**: It reads the YAML and strictly enforces that `name`, `version`, `system`, and `user` keys exist.
2. **Caching**: It uses `functools.lru_cache` to keep loaded prompts in memory, avoiding disk I/O on every AI invocation.
3. **Rendering Placeholders**: The loader accepts dynamic `kwargs` and natively replaces `{{placeholder}}` syntax with string values safely.

### Example Usage in a Node
```python
from app.langgraph.prompt_loader import prompt_loader
from langchain_core.prompts import PromptTemplate

# 1. Fetch and render the prompt
prompt_str = prompt_loader.get_prompt(
    "summary",
    data=complaint_data,
    risk=risk_analysis
)

# 2. Pass to LLM safely
prompt = PromptTemplate.from_template("{rendered_prompt}")
chain = prompt | llm
result = chain.invoke({"rendered_prompt": prompt_str})
```

## Adding New Prompts
1. Create a `.yaml` file in this directory.
2. Follow the required schema (do not omit `system` or `user`).
3. Add any dynamic inputs surrounded by double braces (e.g., `{{variable_name}}`).
4. Invoke `prompt_loader.get_prompt("filename_without_extension", variable_name="value")`.
