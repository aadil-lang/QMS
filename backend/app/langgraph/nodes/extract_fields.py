import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.prompt_loader import prompt_loader
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def extract_fields_node(state: ComplaintState) -> ComplaintState:
    """Extracts structured JSON from cleaned text."""
    logger.info("Executing extract_fields_node")
    if state.get("error") or not state.get("clean_text"):
        return state

    try:
        llm = get_llm()
        structured_llm = llm.with_structured_output(ExtractionSchema)
        
        prompt_str = prompt_loader.get_prompt("extract_fields", text=state["clean_text"])
        
        # We pass the fully rendered string safely to avoid PromptTemplate crashing on raw braces
        prompt = PromptTemplate.from_template("{rendered_prompt}")
        chain = prompt | structured_llm
        
        extracted_data = chain.invoke({"rendered_prompt": prompt_str})
        state["extracted_data"] = extracted_data
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        state["error"] = f"Extraction failed: {str(e)}"
    
    return state
