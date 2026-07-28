import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompts import SUMMARY_PROMPT
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def summary_node(state: ComplaintState) -> ComplaintState:
    """Generates a concise executive summary."""
    logger.info("Executing summary_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt = PromptTemplate.from_template(SUMMARY_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "risk": json.dumps(state.get("risk_analysis", {})),
            "capa": state.get("capa", "")  # Note: CAPA might not be generated yet depending on graph order
        })
        
        state["summary"] = result.content
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        state["error"] = f"Summary failed: {str(e)}"

    return state
