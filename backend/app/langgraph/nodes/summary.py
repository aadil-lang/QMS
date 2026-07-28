import logging
import json
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def summary_node(state: ComplaintState) -> Dict[str, Any]:
    """Generates a concise executive summary."""
    logger.info("Executing summary_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        risk_data = {
            "level": state.risk_response.risk_level.value if state.risk_response else "Unknown",
            "reasoning": state.risk_response.reasoning if state.risk_response else "No reasoning provided",
            "confidence": state.risk_response.confidence if state.risk_response else 0.0
        }
        
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "summary",
            data=state.complaint_fields.model_dump_json(),
            risk=json.dumps(risk_data),
            capa=state.capa or ""
        )
        
        ai_client = get_ai_client()
        result = await ai_client.generate(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt
        )
        
        return {"summary": result}
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        return {"errors": [f"Summary failed: {str(e)}"]}
