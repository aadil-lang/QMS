import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompts import CAPA_PROMPT
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def capa_node(state: ComplaintState) -> ComplaintState:
    """Recommends CAPA."""
    logger.info("Executing capa_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt = PromptTemplate.from_template(CAPA_PROMPT)
        chain = prompt | llm
        
        result = chain.invoke({
            "data": state["extracted_data"].model_dump_json(),
            "root_cause": state.get("root_cause", "")
        })
        
        state["capa"] = result.content
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        state["error"] = f"CAPA failed: {str(e)}"

    return state
