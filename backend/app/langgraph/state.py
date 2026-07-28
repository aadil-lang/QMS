from typing import Optional, Dict, Any, Annotated
import operator
from pydantic import BaseModel, Field, ConfigDict

from app.models.complaint import Severity

from app.schemas.ai_responses import (
    RiskAssessmentResponse,
    SummaryResponse,
    RootCauseResponse,
    CAPAResponse
)

class ExtractionSchema(BaseModel):
    """Structured output expected from the PDF extraction."""
    complaint_type: str = Field(description="The category or type of the complaint.")
    description: str = Field(description="Detailed description of the issue or complaint.")
    severity: str = Field(description="Assessed severity (LOW, MEDIUM, HIGH, CRITICAL).")
    batch_number: str = Field(description="The batch or lot number associated with the product.")
    manufacturing_date: str = Field(description="Manufacturing date in YYYY-MM-DD format.")
    expiry_date: str = Field(description="Expiry date in YYYY-MM-DD format.")
    customer_name: Optional[str] = Field(None, description="Name of the customer if identified.")
    product_name: Optional[str] = Field(None, description="Name of the product if identified.")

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
    validation_result: Optional[Dict[str, Any]] = Field(default=None, description="Results of validation logic.")
    
    risk_response: Optional[RiskAssessmentResponse] = Field(default=None, description="Strongly typed Risk Assessment output.")
    
    summary_response: Optional[SummaryResponse] = Field(default=None, description="Strongly typed Executive Summary output.")
    root_cause_response: Optional[RootCauseResponse] = Field(default=None, description="Strongly typed Root Cause output.")
    capa_response: Optional[CAPAResponse] = Field(default=None, description="Strongly typed CAPA output.")
    
    # We use Annotated and operator.add so that if multiple nodes return {"errors": ["..."]}, 
    # LangGraph merges them into a single list rather than overwriting.
    errors: Annotated[list[str], operator.add] = Field(default_factory=list, description="List of accumulated errors.")
    
    final_response: Optional[Dict[str, Any]] = Field(default=None, description="The final structured JSON output of the pipeline.")
