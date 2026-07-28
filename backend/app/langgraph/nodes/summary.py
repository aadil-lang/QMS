import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

logger = logging.getLogger(__name__)

def summary_node(state: ComplaintState) -> ComplaintState:
    """Generates a concise executive summary."""
    logger.info("Executing summary_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "summary",
            data=state["extracted_data"].model_dump_json(),
            risk=json.dumps(state.get("risk_analysis", {})),
            capa=state.get("capa", "")
        )
        
        ai_client = get_ai_client()
        result = ai_client.generate(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt
        )
        
        state["summary"] = result
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        state["error"] = f"Summary failed: {str(e)}"

    return state
