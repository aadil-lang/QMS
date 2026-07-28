import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from pydantic import BaseModel
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

from typing import Any, Dict

logger = logging.getLogger(__name__)

class RiskSchema(BaseModel):
    risk: str
    confidence: float

async def risk_node(state: ComplaintState) -> Dict[str, Any]:
    """Analyzes risk and confidence."""
    logger.info("Executing risk_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt("risk_assessment", data=state.complaint_fields.model_dump_json())
        
        ai_client = get_ai_client()
        risk_data = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=RiskSchema
        )
        
        return {
            "risk_assessment": risk_data.risk,
            "confidence": risk_data.confidence
        }

    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        return {"errors": [f"Risk analysis failed: {str(e)}"]}
