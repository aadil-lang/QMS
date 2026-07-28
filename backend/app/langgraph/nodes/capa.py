import logging
from pydantic import ValidationError
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.schemas.ai_responses import CAPAResponse

from typing import Any, Dict

logger = logging.getLogger(__name__)

import json
import time
import asyncio
from groq import APITimeoutError

async def capa_node(state: ComplaintState) -> Dict[str, Any]:
    """
    Recommends CAPA using rich structured context from upstream nodes.
    
    Inputs:
    - state.complaint_fields: Validated extracted fields.
    - state.risk_response: Validated RiskAssessmentResponse.
    - state.summary_response: Validated SummaryResponse.
    - state.root_cause_response: Validated RootCauseResponse.
    
    Outputs:
    - Dict containing 'capa_response' (CAPAResponse).
    
    Failure Scenarios:
    - Missing inputs: Returns empty dict to short-circuit.
    - Validation error: Appends to state.errors.
    - AI Timeout/API error: Appends to state.errors without crashing.
    """
    logger.info("capa_node started")
    start_time = time.perf_counter()
    
    if state.errors or not state.complaint_fields:
        logger.info("capa_node completed early due to missing fields or existing errors")
        return {}

    try:
        risk_data = {
            "level": state.risk_response.risk_level.value if state.risk_response else "Unknown",
            "reasoning": state.risk_response.reasoning if state.risk_response else "No reasoning provided",
            "confidence": state.risk_response.confidence if state.risk_response else 0.0
        }
        
        summary_text = state.summary_response.summary if state.summary_response else "No summary available."
        
        # Join root causes into a readable string for the CAPA prompt
        if state.root_cause_response and state.root_cause_response.probable_root_causes:
            rc_str = "\n".join(f"- {rc}" for rc in state.root_cause_response.probable_root_causes)
        else:
            rc_str = "No root causes identified."

        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "capa",
            data=state.complaint_fields.model_dump_json(),
            risk=json.dumps(risk_data),
            summary=summary_text,
            root_cause=rc_str
        )
        logger.debug("Prompt loaded successfully for capa_node")
        
        logger.info("Initiating AI invocation for CAPA recommendation")
        ai_client = get_ai_client()
        capa_resp = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=CAPAResponse
        )
        logger.info("AI response validated successfully against CAPAResponse schema")
        
        duration = time.perf_counter() - start_time
        logger.info(f"capa_node completed in {duration:.2f}s")
        return {"capa_response": capa_resp}
        
    except ValidationError as e:
        logger.error(f"Validation failed during CAPA generation: {e}")
        return {"errors": [f"CAPA validation failed: {str(e)}"]}
    except APITimeoutError as e:
        logger.error(f"AI Timeout during CAPA generation: {e}")
        return {"errors": [f"CAPA generation timed out: {str(e)}"]}
    except ValueError as e:
        logger.error(f"Malformed AI response or parsing failure: {e}")
        return {"errors": [f"CAPA parsing failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Unexpected error during CAPA recommendation: {e}")
        return {"errors": [f"CAPA failed: {str(e)}"]}
