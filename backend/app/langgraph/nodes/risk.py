import logging
import json
from langchain_core.prompts import PromptTemplate
from pydantic import ValidationError

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.schemas.ai_responses import RiskAssessmentResponse

from typing import Any, Dict

logger = logging.getLogger(__name__)

async def risk_node(state: ComplaintState) -> Dict[str, Any]:
    """Analyzes risk and maps to RiskAssessmentResponse model."""
    logger.info("Executing risk_node")
    if state.errors or not state.complaint_fields:
        return {}

    try:
        sys_prompt, usr_prompt = prompt_loader.get_prompt("risk_assessment", data=state.complaint_fields.model_dump_json())
        
        ai_client = get_ai_client()
        risk_response = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=RiskAssessmentResponse
        )
        
        return {
            "risk_response": risk_response
        }

    except ValidationError as e:
        # ai_client retries failed, meaning the LLM could not produce a valid enum or bounds.
        logger.error(f"Validation failed during risk analysis: {e}")
        return {"errors": [f"Risk validation failed: {str(e)}"]}
    except ValueError as e:
        logger.error(f"Failed to parse risk response: {e}")
        return {"errors": [f"Risk analysis failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        return {"errors": [f"Risk analysis failed: {str(e)}"]}
