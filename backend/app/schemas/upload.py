from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.ai_responses import (
    CAPAResponse,
    ExtractionSchema,
    HumanReviewResponse,
    RiskAssessmentResponse,
    RootCauseResponse,
    SummaryResponse,
    ValidationResult,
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
    extracted_fields: ExtractionSchema | None = None
    validation_result: ValidationResult | None = None
    risk_assessment: RiskAssessmentResponse | None = None
    summary: SummaryResponse | None = None
    root_cause: RootCauseResponse | None = None
    capa: CAPAResponse | None = None
    human_review: HumanReviewResponse | None = None
    
    errors: list[str] = []
