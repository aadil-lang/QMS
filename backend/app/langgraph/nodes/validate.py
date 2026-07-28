import logging
from app.langgraph.state import ComplaintState

from typing import Any, Dict

logger = logging.getLogger(__name__)

def validate_node(state: ComplaintState) -> Dict[str, Any]:
    """Validates the extracted data for completeness."""
    logger.info("Executing validate_node")
    if state.errors or not state.complaint_fields:
        return {}

    ext = state.complaint_fields
    issues = []
    if ext.batch_number in ["UNKNOWN", "", None]:
        issues.append("Missing batch number")
    if ext.manufacturing_date in ["UNKNOWN", "", None]:
        issues.append("Missing manufacturing date")
    if ext.expiry_date in ["UNKNOWN", "", None]:
        issues.append("Missing expiry date")
    
    return {
        "validation_result": {
            "valid": len(issues) == 0,
            "issues": issues
        }
    }
