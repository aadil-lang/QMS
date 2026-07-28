import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from pydantic import BaseModel
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

logger = logging.getLogger(__name__)

class RiskSchema(BaseModel):
    risk: str
    confidence: float

def risk_node(state: ComplaintState) -> ComplaintState:
    """Analyzes risk and confidence."""
    logger.info("Executing risk_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt("risk_assessment", data=state["extracted_data"].model_dump_json())
        
        ai_client = get_ai_client()
        risk_data = ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=RiskSchema
        )
        
        state["risk_analysis"] = risk_data.model_dump()

    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        state["error"] = f"Risk analysis failed: {str(e)}"

    return state
