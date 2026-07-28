import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def root_cause_node(state: ComplaintState) -> Dict[str, Any]:
    """Infers potential root causes."""
    logger.info("Executing root_cause_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        risk_data = {
            "level": state.risk_response.risk_level.value if state.risk_response else "Unknown",
            "reasoning": state.risk_response.reasoning if state.risk_response else "No reasoning provided",
            "confidence": state.risk_response.confidence if state.risk_response else 0.0
        }
        
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "root_cause",
            data=state.complaint_fields.model_dump_json(),
            risk=json.dumps(risk_data)
        )
        
        ai_client = get_ai_client()
        result = await ai_client.generate(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt
        )
        
        return {"root_cause": result}
    except Exception as e:
        logger.error(f"Root cause analysis failed: {e}")
        return {"errors": [f"Root cause failed: {str(e)}"]}
