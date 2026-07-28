from pydantic import BaseModel, Field, field_validator
from app.models.complaint import Severity

class RiskAssessmentResponse(BaseModel):
    """Strongly typed output model for the Risk Assessment node."""
    risk_level: Severity = Field(
        description="Assessed risk level mapped strictly to the Severity enum (LOW, MEDIUM, HIGH, CRITICAL)."
    )
    confidence: float = Field(
        description="Confidence score between 0.0 and 1.0."
    )
    reasoning: str = Field(
        description="Detailed reasoning explaining the risk assessment."
    )

    @field_validator('confidence')
    @classmethod
    def check_confidence(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v

class SummaryResponse(BaseModel):
    """Strongly typed output model for the Summary node."""
    summary: str = Field(description="Executive summary of the complaint.")

class RootCauseResponse(BaseModel):
    """Strongly typed output model for the Root Cause node."""
    root_cause: str = Field(description="Inferred root cause analysis.")

class CAPAResponse(BaseModel):
    """Strongly typed output model for the CAPA node."""
    capa: str = Field(description="Recommended Corrective and Preventive Actions.")
