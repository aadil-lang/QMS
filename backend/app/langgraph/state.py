import operator
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_responses import (
    CAPAResponse,
    ExtractionSchema,
    HumanReviewResponse,
    RiskAssessmentResponse,
    RootCauseResponse,
    SummaryResponse,
    ValidationResult,
)


class ComplaintState(BaseModel):
    """
    Strongly typed, immutable state object passed between LangGraph nodes.
    Nodes must return a dictionary of updates rather than mutating this instance.
    """
    model_config = ConfigDict(frozen=True)

    uploaded_file_path: str | None = Field(default=None, description="Path to the uploaded PDF file on disk.")
    document_text: str | None = Field(default=None, description="Raw text extracted from the PDF.")
    cleaned_text: str | None = Field(default=None, description="Normalized and cleaned text.")
    
    complaint_fields: ExtractionSchema | None = Field(default=None, description="Structured fields extracted from text.")
    validation_result: ValidationResult | None = Field(default=None, description="Results of validation logic.")
    
    risk_response: RiskAssessmentResponse | None = Field(default=None, description="Strongly typed Risk Assessment output.")
    
    summary_response: SummaryResponse | None = Field(default=None, description="Strongly typed Executive Summary output.")
    root_cause_response: RootCauseResponse | None = Field(default=None, description="Strongly typed Root Cause output.")
    capa_response: CAPAResponse | None = Field(default=None, description="Strongly typed CAPA output.")
    human_review_response: HumanReviewResponse | None = Field(default=None, description="Strongly typed Human Review output.")
    
    # We use Annotated and operator.add so that if multiple nodes return {"errors": ["..."]}, 
    # LangGraph merges them into a single list rather than overwriting.
    errors: Annotated[list[str], operator.add] = Field(default_factory=list, description="List of accumulated errors.")
    
    final_response: dict[str, Any] | None = Field(default=None, description="The final structured JSON output of the pipeline.")
