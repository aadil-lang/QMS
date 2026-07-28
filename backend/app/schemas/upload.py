from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel

from app.schemas.ai_responses import (
    ExtractionSchema,
    ValidationResult,
    RiskAssessmentResponse,
    SummaryResponse,
    RootCauseResponse,
    CAPAResponse,
    HumanReviewResponse
)
from app.schemas.complaint import ComplaintResponse

class FileMetadata(BaseModel):
    id: UUID
    filename: str
    original_filename: str
    mime_type: str
    size: int
    storage_path: str
    uploaded_at: datetime

class ComplaintAnalysisResponse(BaseModel):
    """
    Rich structured response returned immediately after synchronous 
    LangGraph PDF processing. Contains both the persisted complaint DB record 
    and the high-resolution AI objects.
    """
    success: bool
    file: FileMetadata
    complaint: ComplaintResponse
    
    # LangGraph State Payloads
    extracted_fields: Optional[ExtractionSchema] = None
    validation_result: Optional[ValidationResult] = None
    risk_assessment: Optional[RiskAssessmentResponse] = None
    summary: Optional[SummaryResponse] = None
    root_cause: Optional[RootCauseResponse] = None
    capa: Optional[CAPAResponse] = None
    human_review: Optional[HumanReviewResponse] = None
    
    errors: list[str] = []
