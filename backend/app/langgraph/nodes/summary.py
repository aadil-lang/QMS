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

import time
import asyncio
from groq import APITimeoutError

async def summary_node(state: ComplaintState) -> Dict[str, Any]:
    """
    Generates a concise executive summary suitable for QA review.
    
    Inputs:
    - state.complaint_fields: Validated extracted fields.
    - state.risk_response: Validated RiskAssessmentResponse.
    - state.capa_response: Validated CAPAResponse (optional).
    
    Outputs:
    - Dict containing 'summary_response' (SummaryResponse).
    
    Failure Scenarios:
    - Missing inputs: Returns empty dict to short-circuit.
    - Validation error: Appends to state.errors.
    - AI Timeout/API error: Appends to state.errors without crashing.
    """
    logger.info("summary_node started")
    start_time = time.perf_counter()
    
    if state.errors or not state.complaint_fields:
        logger.info("summary_node completed early due to missing fields or existing errors")
        return {}

    try:
        risk_data = {
            "level": state.risk_response.risk_level.value if state.risk_response else "Unknown",
            "reasoning": state.risk_response.reasoning if state.risk_response else "No reasoning provided",
            "confidence": state.risk_response.confidence if state.risk_response else 0.0
        }
        
        # Safely extract CAPA actions if available
        capa_str = ""
        if state.capa_response:
            capa_str = f"Corrective: {', '.join(state.capa_response.corrective_actions)}. " \
                       f"Preventive: {', '.join(state.capa_response.preventive_actions)}."

        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "summary",
            data=state.complaint_fields.model_dump_json(),
            risk=json.dumps(risk_data),
            capa=capa_str
        )
        logger.debug("Prompt loaded successfully for summary_node")
        
        logger.info("Initiating AI invocation for summary generation")
        ai_client = get_ai_client()
        summary_resp = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=SummaryResponse
        )
        logger.info("AI response validated successfully against SummaryResponse schema")
        
        duration = time.perf_counter() - start_time
        logger.info(f"summary_node completed in {duration:.2f}s")
        return {"summary_response": summary_resp}
        
    except ValidationError as e:
        logger.error(f"Validation failed during summary generation: {e}")
        return {"errors": [f"Summary validation failed: {str(e)}"]}
    except APITimeoutError as e:
        logger.error(f"AI Timeout during summary generation: {e}")
        return {"errors": [f"Summary generation timed out: {str(e)}"]}
    except ValueError as e:
        logger.error(f"Malformed AI response or parsing failure: {e}")
        return {"errors": [f"Summary parsing failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Unexpected error during summary generation: {e}")
        return {"errors": [f"Summary failed: {str(e)}"]}
