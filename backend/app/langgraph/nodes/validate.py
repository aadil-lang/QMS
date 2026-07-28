import logging
from typing import Any, Dict
from datetime import datetime

from pydantic import ValidationError

from app.langgraph.state import ComplaintState
from app.schemas.complaint import ComplaintUpdate
from app.models.complaint import Severity

logger = logging.getLogger(__name__)

async def validate_node(state: ComplaintState) -> Dict[str, Any]:
    """Validates the extracted data for completeness and consistency."""
    logger.info("Executing validate_node")
    if state.errors or not state.complaint_fields:
        return {}

    ext = state.complaint_fields
    missing_fields = []
    validation_errors = []

    # 1. Missing fields check
    required_fields = ["batch_number", "manufacturing_date", "expiry_date", "complaint_type", "description", "severity"]
    for field in required_fields:
        val = getattr(ext, field, None)
        if not val or (isinstance(val, str) and val.strip().upper() == "UNKNOWN"):
            missing_fields.append(field)

    # 2. Enum parsing
    severity_val = None
    if "severity" not in missing_fields:
        try:
            severity_val = Severity(ext.severity.upper())
        except ValueError:
            validation_errors.append(f"Invalid severity enum: {ext.severity}")

    # 3. Date parsing
    mfg_date = None
    if "manufacturing_date" not in missing_fields:
        try:
            mfg_date = datetime.strptime(ext.manufacturing_date, "%Y-%m-%d").date()
        except ValueError:
            validation_errors.append(f"Invalid manufacturing_date format: {ext.manufacturing_date}")
            
    exp_date = None
    if "expiry_date" not in missing_fields:
        try:
            exp_date = datetime.strptime(ext.expiry_date, "%Y-%m-%d").date()
        except ValueError:
            validation_errors.append(f"Invalid expiry_date format: {ext.expiry_date}")

    # 4. Pydantic validation reuse (Length, Pattern, Date Consistency)
    try:
        ComplaintUpdate(
            batch_number=ext.batch_number if "batch_number" not in missing_fields else None,
            manufacturing_date=mfg_date,
            expiry_date=exp_date,
            description=ext.description if "description" not in missing_fields else None,
            severity=severity_val
        )
    except ValidationError as e:
        for err in e.errors():
            loc = err.get("loc", ["unknown"])
            field_name = loc[0] if len(loc) > 0 else "unknown"
            msg = err.get("msg", "Validation error")
            validation_errors.append(f"{field_name}: {msg}")
    
    is_valid = len(missing_fields) == 0 and len(validation_errors) == 0
    updates = {
        "validation_result": {
            "valid": is_valid,
            "missing_fields": missing_fields,
            "validation_errors": validation_errors
        }
    }
    
    if not is_valid:
        # Trigger the circuit breaker by appending to the errors list
        updates["errors"] = ["Data validation failed. See validation_result for details."]
        
    return updates
