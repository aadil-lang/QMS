import logging
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

logger = logging.getLogger(__name__)

def capa_node(state: ComplaintState) -> ComplaintState:
    """Recommends CAPA."""
    logger.info("Executing capa_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "capa",
            data=state["extracted_data"].model_dump_json(),
            root_cause=state.get("root_cause", "")
        )
        
        ai_client = get_ai_client()
        result = ai_client.generate(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt
        )
        
        state["capa"] = result
    except Exception as e:
        logger.error(f"CAPA recommendation failed: {e}")
        state["error"] = f"CAPA failed: {str(e)}"

    return state
