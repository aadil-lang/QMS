from typing import Optional, Dict, Any, Annotated
import operator
from pydantic import BaseModel, Field, ConfigDict

from app.models.complaint import Severity

from app.schemas.ai_responses import (
    ExtractionSchema,
    ValidationResult,
    RiskAssessmentResponse,
    SummaryResponse,
    RootCauseResponse,
    CAPAResponse
)

class ComplaintState(BaseModel):
    """
    Strongly typed, immutable state object passed between LangGraph nodes.
    Nodes must return a dictionary of updates rather than mutating this instance.
    """
    model_config = ConfigDict(frozen=True)

    uploaded_file_path: Optional[str] = Field(default=None, description="Path to the uploaded PDF file on disk.")
    document_text: Optional[str] = Field(default=None, description="Raw text extracted from the PDF.")
    cleaned_text: Optional[str] = Field(default=None, description="Normalized and cleaned text.")
    
    complaint_fields: Optional[ExtractionSchema] = Field(default=None, description="Structured fields extracted from text.")
    validation_result: Optional[ValidationResult] = Field(default=None, description="Results of validation logic.")
    
    risk_response: Optional[RiskAssessmentResponse] = Field(default=None, description="Strongly typed Risk Assessment output.")
    
    summary_response: Optional[SummaryResponse] = Field(default=None, description="Strongly typed Executive Summary output.")
    root_cause_response: Optional[RootCauseResponse] = Field(default=None, description="Strongly typed Root Cause output.")
    capa_response: Optional[CAPAResponse] = Field(default=None, description="Strongly typed CAPA output.")
    
    # We use Annotated and operator.add so that if multiple nodes return {"errors": ["..."]}, 
    # LangGraph merges them into a single list rather than overwriting.
    errors: Annotated[list[str], operator.add] = Field(default_factory=list, description="List of accumulated errors.")
    
    final_response: Optional[Dict[str, Any]] = Field(default=None, description="The final structured JSON output of the pipeline.")
