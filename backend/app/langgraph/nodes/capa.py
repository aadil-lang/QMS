import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.langgraph.utils import get_llm

logger = logging.getLogger(__name__)

def capa_node(state: ComplaintState) -> ComplaintState:
    """Recommends CAPA."""
    logger.info("Executing capa_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        llm = get_llm()
        prompt_str = prompt_loader.get_prompt(
            "capa",
            data=state["extracted_data"].model_dump_json(),
            root_cause=state.get("root_cause", "")
        )
        
        prompt = PromptTemplate.from_template("{rendered_prompt}")
        chain = prompt | llm
        
        result = chain.invoke({"rendered_prompt": prompt_str})
        
        state["capa"] = result.content
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        state["error"] = f"CAPA failed: {str(e)}"

    return state
