from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.complaint import Severity


class ExtractionSchema(BaseModel):
    """Structured output expected from the PDF extraction."""
    complaint_type: str = Field(description="The category or type of the complaint.")
    description: str = Field(description="Detailed description of the issue or complaint.")
    severity: str = Field(description="Assessed severity (LOW, MEDIUM, HIGH, CRITICAL).")
    batch_number: str = Field(description="The batch or lot number associated with the product.")
    manufacturing_date: str = Field(description="Manufacturing date in MM/YYYY format.")
    expiry_date: str = Field(description="Expiry date in MM/YYYY format.")
    customer_name: str | None = Field(None, description="Name of the customer if identified.")
    customer_email: str | None = Field(None, description="Email address of the customer if identified.")
    customer_phone: str | None = Field(None, description="Phone number of the customer if identified.")
    customer_organization: str | None = Field(None, description="Organization or company of the customer if identified.")
    customer_address: str | None = Field(None, description="Physical address of the customer if identified.")
    product_name: str | None = Field(None, description="Name of the product if identified.")
    complaint_date: str | None = Field(None, description="Date of the complaint if identified, ideally in YYYY-MM-DD format.")

    @field_validator('manufacturing_date', 'expiry_date')
    @classmethod
    def format_date_to_mm_yyyy(cls, v: str) -> str:
        if not v or v.upper() == "UNKNOWN":
            return v
        from datetime import datetime
        try:
            datetime.strptime(v, "%m/%Y")
            return v
        except ValueError:
            pass
            
        for fmt in ("%B %Y", "%b %Y", "%B, %Y", "%b, %Y", "%Y-%m-%d"):
            try:
                parsed_date = datetime.strptime(v.strip(), fmt)
                return parsed_date.strftime("%m/%Y")
            except ValueError:
                pass
                
        return v

class ValidationResult(BaseModel):
    """Result of the validation logic."""
    valid: bool
    missing_fields: list[str] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)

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
    probable_root_causes: list[str] = Field(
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
    corrective_actions: list[str] = Field(
        description="List of corrective actions.",
        min_length=1
    )
    preventive_actions: list[str] = Field(
        description="List of preventive actions.",
        min_length=1
    )
    reasoning: str | None = Field(
        default=None, 
        description="Reasoning for the recommended actions."
    )

class HumanReviewResponse(BaseModel):
    """Strongly typed output model for a Human Review routing node."""
    needs_human_review: bool = Field(description="Whether the complaint requires human review.")
    review_reason: str | None = Field(default=None, description="Reason why human review is required.")
    review_priority: Severity | None = Field(default=None, description="Priority of the required review.")

    @model_validator(mode='after')
    def check_review_reason(self) -> 'HumanReviewResponse':
        if self.needs_human_review and (not self.review_reason or not self.review_priority):
            raise ValueError("review_reason and review_priority must be provided if needs_human_review is True")
        return self
