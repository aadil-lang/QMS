import logging
import json
from pydantic import ValidationError
from langchain_core.prompts import PromptTemplate

from app.langgraph.state import ComplaintState
from app.langgraph.prompt_loader import prompt_loader
from app.core.deps import get_ai_client
from app.schemas.ai_responses import RootCauseResponse

from typing import Any, Dict

logger = logging.getLogger(__name__)

import time
import asyncio
from groq import APITimeoutError

async def root_cause_node(state: ComplaintState) -> Dict[str, Any]:
    """
    Infers potential root causes using rich structured context from upstream nodes.
    
    Inputs:
    - state.complaint_fields: Validated extracted fields.
    - state.risk_response: Validated RiskAssessmentResponse.
    - state.summary_response: Validated SummaryResponse.
    
    Outputs:
    - Dict containing 'root_cause_response' (RootCauseResponse).
    
    Failure Scenarios:
    - Missing inputs: Returns empty dict to short-circuit.
    - Validation error: Appends to state.errors.
    - AI Timeout/API error: Appends to state.errors without crashing.
    """
    logger.info("root_cause_node started")
    start_time = time.perf_counter()
    
    if state.errors or not state.complaint_fields:
        logger.info("root_cause_node completed early due to missing fields or existing errors")
        return {}

    try:
        risk_data = {
            "level": state.risk_response.risk_level.value if state.risk_response else "Unknown",
            "reasoning": state.risk_response.reasoning if state.risk_response else "No reasoning provided",
            "confidence": state.risk_response.confidence if state.risk_response else 0.0
        }
        
        summary_text = state.summary_response.summary if state.summary_response else "No summary available."
        
        sys_prompt, usr_prompt = prompt_loader.get_prompt(
            "root_cause",
            data=state.complaint_fields.model_dump_json(),
            risk=json.dumps(risk_data),
            summary=summary_text
        )
        logger.debug("Prompt loaded successfully for root_cause_node")
        
        logger.info("Initiating AI invocation for root cause inference")
        ai_client = get_ai_client()
        rc_resp = await ai_client.generate_structured(
            system_prompt=sys_prompt,
            user_prompt=usr_prompt,
            schema=RootCauseResponse
        )
        logger.info("AI response validated successfully against RootCauseResponse schema")
        
        duration = time.perf_counter() - start_time
        logger.info(f"root_cause_node completed in {duration:.2f}s")
        return {"root_cause_response": rc_resp}
        
    except ValidationError as e:
        logger.error(f"Validation failed during root cause generation: {e}")
        return {"errors": [f"Root cause validation failed: {str(e)}"]}
    except APITimeoutError as e:
        logger.error(f"AI Timeout during root cause generation: {e}")
        return {"errors": [f"Root cause generation timed out: {str(e)}"]}
    except ValueError as e:
        logger.error(f"Malformed AI response or parsing failure: {e}")
        return {"errors": [f"Root cause parsing failed: {str(e)}"]}
    except Exception as e:
        logger.error(f"Unexpected error during root cause generation: {e}")
        return {"errors": [f"Root cause failed: {str(e)}"]}
