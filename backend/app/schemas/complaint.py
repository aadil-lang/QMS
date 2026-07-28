from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.complaint import ComplaintSource, ComplaintStatus, Severity


# ---------------------------------------------------------------------------
# Base schemas
# ---------------------------------------------------------------------------

class ComplaintBase(BaseModel):
    customer_id: UUID
    product_id: UUID
    batch_number: str = Field(..., max_length=100)
    manufacturing_date: date
    expiry_date: date
    complaint_type: str = Field(..., max_length=100)
    description: str = Field(..., min_length=10)
    severity: Severity
    source: ComplaintSource = ComplaintSource.MANUAL
    uploaded_file_path: Optional[str] = None

    @field_validator("expiry_date")
    @classmethod
    def check_dates(cls, v: date, info) -> date:
        mfg_date = info.data.get("manufacturing_date")
        if mfg_date and v < mfg_date:
            raise ValueError("Expiry date cannot be before manufacturing date")
        return v


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class ComplaintCreate(ComplaintBase):
    pass


class ComplaintUpdate(BaseModel):
    customer_id: Optional[UUID] = None
    product_id: Optional[UUID] = None
    batch_number: Optional[str] = Field(None, max_length=100)
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    complaint_type: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, min_length=10)
    severity: Optional[Severity] = None
    source: Optional[ComplaintSource] = None
    uploaded_file_path: Optional[str] = None
    
    # AI Fields
    ai_summary: Optional[str] = None
    ai_risk: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_root_cause: Optional[str] = None
    ai_capa: Optional[str] = None


class ComplaintStatusUpdate(BaseModel):
    status: ComplaintStatus


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------

class ComplaintResponse(ComplaintBase):
    id: UUID
    complaint_number: str
    status: ComplaintStatus
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    # AI Fields
    ai_summary: Optional[str] = None
    ai_risk: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_root_cause: Optional[str] = None
    ai_capa: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ComplaintListResponse(BaseModel):
    items: list[ComplaintResponse]
    total: int
    page: int
    size: int
