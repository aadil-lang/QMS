import logging
from app.langgraph.state import ComplaintState

logger = logging.getLogger(__name__)

def validate_node(state: ComplaintState) -> ComplaintState:
    """Validates the extracted data for completeness."""
    logger.info("Executing validate_node")
    if state.get("error") or not state.get("extracted_data"):
        return state

    ext = state["extracted_data"]
    issues = []
    if ext.batch_number in ["UNKNOWN", "", None]:
        issues.append("Missing batch number")
    if ext.manufacturing_date in ["UNKNOWN", "", None]:
        issues.append("Missing manufacturing date")
    if ext.expiry_date in ["UNKNOWN", "", None]:
        issues.append("Missing expiry date")
    
    state["validation_results"] = {
        "valid": len(issues) == 0,
        "issues": issues
    }
    return state
