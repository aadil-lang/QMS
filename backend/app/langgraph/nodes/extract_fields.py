import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.prompts import EXTRACTION_PROMPT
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
        prompt = PromptTemplate.from_template(EXTRACTION_PROMPT)
        chain = prompt | structured_llm
        
        extracted_data = chain.invoke({"text": state["clean_text"]})
        state["extracted_data"] = extracted_data
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        state["error"] = f"Extraction failed: {str(e)}"
    
    return state
