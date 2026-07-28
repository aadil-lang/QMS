import re
from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.complaint import ComplaintSource, ComplaintStatus, Severity


# ---------------------------------------------------------------------------
# Base schemas
# ---------------------------------------------------------------------------

class ComplaintBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_id: UUID
    product_id: UUID
    batch_number: str = Field(..., max_length=100)
    manufacturing_date: date
    expiry_date: date
    complaint_type: str = Field(..., max_length=100)
    description: str = Field(..., min_length=10, max_length=5000)
    severity: Severity
    source: ComplaintSource = ComplaintSource.MANUAL
    uploaded_file_path: Optional[str] = None

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: str) -> str:
        if not re.match(r"^[A-Za-z0-9\-_]+$", v):
            raise ValueError("Batch number can only contain alphanumeric characters, hyphens, and underscores.")
        return v

    @model_validator(mode="after")
    def validate_dates(self) -> "ComplaintBase":
        if self.manufacturing_date and self.expiry_date:
            if self.expiry_date <= self.manufacturing_date:
                raise ValueError("Expiry date must be strictly after the manufacturing date.")
        return self


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class ComplaintCreate(ComplaintBase):
    pass


class ComplaintUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_id: Optional[UUID] = None
    product_id: Optional[UUID] = None
    batch_number: Optional[str] = Field(None, max_length=100)
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    complaint_type: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, min_length=10, max_length=5000)
    severity: Optional[Severity] = None
    source: Optional[ComplaintSource] = None
    uploaded_file_path: Optional[str] = None
    
    # AI Fields
    ai_summary: Optional[str] = None
    ai_risk: Optional[Severity] = None
    ai_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    ai_root_cause: Optional[str] = None
    ai_capa: Optional[str] = None

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not re.match(r"^[A-Za-z0-9\-_]+$", v):
            raise ValueError("Batch number can only contain alphanumeric characters, hyphens, and underscores.")
        return v

    @model_validator(mode="after")
    def validate_dates(self) -> "ComplaintUpdate":
        if self.manufacturing_date and self.expiry_date:
            if self.expiry_date <= self.manufacturing_date:
                raise ValueError("Expiry date must be strictly after the manufacturing date.")
        return self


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
    ai_risk: Optional[Severity] = None
    ai_confidence: Optional[float] = None
    ai_root_cause: Optional[str] = None
    ai_capa: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ComplaintListResponse(BaseModel):
    items: list[ComplaintResponse]
    total: int
    page: int
    size: int
