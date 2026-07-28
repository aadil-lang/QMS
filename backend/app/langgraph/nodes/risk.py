import logging
import json
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field, field_validator

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.models.complaint import Severity

from typing import Any, Dict

logger = logging.getLogger(__name__)

class RiskSchema(BaseModel):
    risk_level: str
    reasoning: str
    confidence: float

    @field_validator('confidence')
    @classmethod
    def check_confidence(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v

async def risk_node(state: ComplaintState) -> Dict[str, Any]:
    """Analyzes risk and maps to Severity enum."""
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
        
        # Centralized Enum mapping
        raw_level = risk_data.risk_level.strip().upper()
        try:
            mapped_severity = Severity(raw_level)
        except ValueError:
            error_msg = f"Invalid risk_level returned by AI: {risk_data.risk_level}. Expected LOW, MEDIUM, HIGH, or CRITICAL."
            logger.error(error_msg)
            return {"errors": [error_msg]}

        return {
            "risk_level": mapped_severity,
            "reasoning": risk_data.reasoning,
            "confidence": risk_data.confidence
        }

    except ValueError as e:
        logger.error(f"Validation failed during risk analysis: {e}")
        return {"errors": [f"Risk validation failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        return {"errors": [f"Risk analysis failed: {str(e)}"]}
