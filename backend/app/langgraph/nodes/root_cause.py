import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompts import ROOT_CAUSE_PROMPT
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def root_cause_node(state: ComplaintState) -> ComplaintState:
    """Infers potential root causes."""
    logger.info("Executing root_cause_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt = PromptTemplate.from_template(ROOT_CAUSE_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "risk": json.dumps(state.get("risk_analysis", {}))
        })
        
        state["root_cause"] = result.content
    except Exception as e:
        logger.error(f"Root cause analysis failed: {e}")
        state["error"] = f"Root cause failed: {str(e)}"

    return state
