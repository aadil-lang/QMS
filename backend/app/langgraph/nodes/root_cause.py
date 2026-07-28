import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def root_cause_node(state: ComplaintState) -> ComplaintState:
    """Infers potential root causes."""
    logger.info("Executing root_cause_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt_str = prompt_loader.get_prompt(
            "root_cause",
            data=state["extracted_data"].model_dump_json(),
            risk=json.dumps(state.get("risk_analysis", {}))
        )
        
        prompt = PromptTemplate.from_template("{rendered_prompt}")
        chain = prompt | llm
        
        result = chain.invoke({"rendered_prompt": prompt_str})
        
        state["root_cause"] = result.content
    except Exception as e:
        logger.error(f"Root cause analysis failed: {e}")
        state["error"] = f"Root cause failed: {str(e)}"

    return state
