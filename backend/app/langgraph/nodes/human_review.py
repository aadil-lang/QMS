import logging
from typing import Any

from app.langgraph.state import ComplaintState

logger = logging.getLogger(__name__)

import time

from app.models.complaint import Severity
from app.schemas.ai_responses import HumanReviewResponse


async def human_review_node(state: ComplaintState) -> dict[str, Any]:
    """
    Evaluates the current ComplaintState deterministically to decide if manual QA review is required.
    Does NOT call the LLM.
    
    Inputs:
    - Entire ComplaintState
    
    Outputs:
    - Dict containing 'human_review_response' (HumanReviewResponse)
    """
    logger.info("human_review_node started")
    start_time = time.perf_counter()
    
    needs_review = False
    review_reason = None
    review_priority = None

    def flag_for_review(reason: str, priority: Severity):
        nonlocal needs_review, review_reason, review_priority
        needs_review = True
        review_reason = reason
        review_priority = priority
        logger.warning(f"Complaint flagged for human review: {reason} (Priority: {priority.value})")

    # Rule 1: Existing Pipeline Errors (Validation failures, LLM Parsing failures, Timeouts)
    if state.errors:
        flag_for_review("Pipeline encountered errors during processing.", Severity.HIGH)

    # Rule 2: Missing Mandatory Data
    elif not state.complaint_fields:
        flag_for_review("Missing extracted complaint fields.", Severity.HIGH)
        
    elif state.complaint_fields.complaint_type == "UNKNOWN" or state.complaint_fields.severity == "UNKNOWN":
        flag_for_review("Missing mandatory field (complaint_type or severity).", Severity.MEDIUM)

    # Rule 3: Risk Assessment Thresholds
    elif not state.risk_response:
        flag_for_review("Missing Risk Assessment.", Severity.HIGH)
        
    elif state.risk_response.risk_level == Severity.CRITICAL:
        flag_for_review("Risk level assessed as CRITICAL.", Severity.CRITICAL)
        
    elif state.risk_response.confidence < 0.8:
        flag_for_review(f"Low AI confidence in Risk Assessment ({state.risk_response.confidence}).", Severity.MEDIUM)

    # Rule 4: Root Cause Thresholds
    elif not state.root_cause_response:
        flag_for_review("Missing Root Cause inference.", Severity.HIGH)
        
    elif state.root_cause_response.confidence < 0.8:
        flag_for_review(f"Low AI confidence in Root Cause inference ({state.root_cause_response.confidence}).", Severity.MEDIUM)

    # Rule 5: CAPA Validity
    elif not state.capa_response:
        flag_for_review("Missing CAPA recommendations.", Severity.HIGH)
        
    elif not state.capa_response.corrective_actions or not state.capa_response.preventive_actions:
        flag_for_review("Empty corrective or preventive actions.", Severity.MEDIUM)
        
    # No Rules Tripped: AI processed successfully and confidently
    else:
        logger.info("Complaint passed all deterministic checks. Standard human verification required.")

    response = HumanReviewResponse(
        needs_human_review=needs_review,
        review_reason=review_reason,
        review_priority=review_priority
    )

    duration = time.perf_counter() - start_time
    logger.info(f"human_review_node completed in {duration:.2f}s")
    
    return {"human_review_response": response}
