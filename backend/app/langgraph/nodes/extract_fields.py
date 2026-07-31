import logging
from typing import Any

from app.core.deps import get_ai_client
from app.langgraph.prompt_loader import prompt_loader
from app.langgraph.state import ComplaintState
from app.schemas.ai_responses import ExtractionSchema

logger = logging.getLogger(__name__)

async def extract_fields_node(state: ComplaintState) -> dict[str, Any]:
    """Extracts structured JSON from cleaned text."""
    logger.info("Executing extract_fields_node")
    if state.errors or not state.cleaned_text:
        return {"errors": ["No text to extract fields from."]}

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt("extract_fields", text=state.cleaned_text)
        
        ai_client = get_ai_client()
        extracted_data = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=ExtractionSchema
        )
        return {"complaint_fields": extracted_data}
    except ValueError as e:
        logger.error(f"Parsing failed: {e}")
        return {
            "validation_result": {
                "valid": False,
                "issues": [f"Failed to parse structured JSON: {e!s}"]
            },
            "errors": [f"Parsing failed: {e!s}"]
        }
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return {"errors": [f"Extraction failed: {e!s}"]}
