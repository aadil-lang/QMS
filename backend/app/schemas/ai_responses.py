from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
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
    probable_root_causes: List[str] = Field(
        description="List of probable root causes. Must never be presented as confirmed conclusions.",
        min_length=1
    )
    reasoning: str = Field(description="Reasoning behind the inferred root causes.")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0.")

    @field_validator('confidence')
    @classmethod
    def check_confidence(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v

class CAPAResponse(BaseModel):
    """Strongly typed output model for the CAPA node."""
    corrective_actions: List[str] = Field(
        description="List of corrective actions.",
        min_length=1
    )
    preventive_actions: List[str] = Field(
        description="List of preventive actions.",
        min_length=1
    )
    reasoning: Optional[str] = Field(
        default=None, 
        description="Reasoning for the recommended actions."
    )

class HumanReviewResponse(BaseModel):
    """Strongly typed output model for a Human Review routing node."""
    needs_human_review: bool = Field(description="Whether the complaint requires human review.")
    review_reason: Optional[str] = Field(default=None, description="Reason why human review is required.")
    review_priority: Optional[Severity] = Field(default=None, description="Priority of the required review.")

    @model_validator(mode='after')
    def check_review_reason(self) -> 'HumanReviewResponse':
        if self.needs_human_review and (not self.review_reason or not self.review_priority):
            raise ValueError("review_reason and review_priority must be provided if needs_human_review is True")
        return self
