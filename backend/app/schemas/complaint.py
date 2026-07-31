import re
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.complaint import ComplaintSource, ComplaintStatus, Severity

# ---------------------------------------------------------------------------
# Base schemas
# ---------------------------------------------------------------------------

class ComplaintBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str
    customer_email: str | None = None
    customer_phone: str | None = None
    customer_organization: str | None = None
    customer_address: str | None = None
    product_name: str | None = None
    product_id: UUID | None = None
    batch_number: str = Field(..., max_length=100)
    manufacturing_date: date
    expiry_date: date
    complaint_date: date | None = None
    complaint_type: str = Field(..., max_length=100)
    description: str = Field(..., min_length=10, max_length=5000)
    severity: Severity
    source: ComplaintSource = ComplaintSource.MANUAL
    uploaded_file_path: str | None = None

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: str) -> str:
        if not re.match(r"^[A-Za-z0-9\-_]+$", v):
            raise ValueError("Batch number can only contain alphanumeric characters, hyphens, and underscores.")
        return v

    @field_validator("manufacturing_date", "expiry_date", "complaint_date", mode="before")
    @classmethod
    def parse_mm_yyyy(cls, v):
        if isinstance(v, str):
            try:
                # Try MM/YYYY first
                parsed = datetime.strptime(v.strip(), "%m/%Y").date()
                return parsed
            except ValueError:
                pass
            
            try:
                # Fallback to standard ISO if needed
                parsed = datetime.strptime(v.strip(), "%Y-%m-%d").date()
                return parsed
            except ValueError:
                pass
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

    customer_name: str | None = None
    customer_email: str | None = None
    customer_phone: str | None = None
    customer_organization: str | None = None
    customer_address: str | None = None
    product_name: str | None = None
    product_id: UUID | None = None
    batch_number: str | None = Field(None, max_length=100)
    manufacturing_date: date | None = None
    expiry_date: date | None = None
    complaint_date: date | None = None
    complaint_type: str | None = Field(None, max_length=100)
    description: str | None = Field(None, min_length=10, max_length=5000)
    severity: Severity | None = None
    source: ComplaintSource | None = None
    uploaded_file_path: str | None = None
    
    # AI Fields
    ai_summary: str | None = None
    ai_risk: Severity | None = None
    ai_confidence: float | None = Field(None, ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    ai_root_cause: str | None = None
    ai_capa: str | None = None

    @field_validator("batch_number")
    @classmethod
    def validate_batch_number(cls, v: str | None) -> str | None:
        if v is not None and not re.match(r"^[A-Za-z0-9\-_]+$", v):
            raise ValueError("Batch number can only contain alphanumeric characters, hyphens, and underscores.")
        return v

    @field_validator("manufacturing_date", "expiry_date", "complaint_date", mode="before")
    @classmethod
    def parse_mm_yyyy(cls, v):
        if isinstance(v, str) and v:
            try:
                parsed = datetime.strptime(v.strip(), "%m/%Y").date()
                return parsed
            except ValueError:
                pass
            
            try:
                parsed = datetime.strptime(v.strip(), "%Y-%m-%d").date()
                return parsed
            except ValueError:
                pass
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
    deleted_at: datetime | None = None

    # AI Fields
    ai_summary: str | None = None
    ai_risk: Severity | None = None
    ai_confidence: float | None = None
    ai_root_cause: str | None = None
    ai_capa: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ComplaintListResponse(BaseModel):
    items: list[ComplaintResponse]
    total: int
    page: int
    size: int
