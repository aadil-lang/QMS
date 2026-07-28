import logging
import json
from pydantic import ValidationError
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.schemas.ai_responses import SummaryResponse

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def summary_node(state: ComplaintState) -> Dict[str, Any]:
    """Generates a concise executive summary using strongly typed Response pattern."""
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
            capa=state.capa_response.capa if state.capa_response else ""
        )
        
        ai_client = get_ai_client()
        summary_resp = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=SummaryResponse
        )
        
        return {"summary_response": summary_resp}
    except ValidationError as e:
        logger.error(f"Validation failed during summary generation: {e}")
        return {"errors": [f"Summary validation failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        return {"errors": [f"Summary failed: {str(e)}"]}
