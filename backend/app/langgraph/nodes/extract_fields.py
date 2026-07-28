import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

logger = logging.getLogger(__name__)

def extract_fields_node(state: ComplaintState) -> ComplaintState:
    """Extracts structured JSON from cleaned text."""
    logger.info("Executing extract_fields_node")
    if state.get("error") or not state.get("clean_text"):
        return state

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt("extract_fields", text=state["clean_text"])
        
        ai_client = get_ai_client()
        extracted_data = ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=ExtractionSchema
        )
        
        state["extracted_data"] = extracted_data
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        state["error"] = f"Extraction failed: {str(e)}"
    
    return state
