import enum
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text, func, CheckConstraint, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.user import User
from app.models.customer import Customer
from app.models.product import Product


class ComplaintStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    AI_ANALYZED = "AI_ANALYZED"
    UNDER_REVIEW = "UNDER_REVIEW"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Severity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ComplaintSource(str, enum.Enum):
    PDF = "PDF"
    EMAIL = "EMAIL"
    IMAGE = "IMAGE"
    MANUAL = "MANUAL"


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    complaint_number: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    
    # Foreign Keys
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id"), nullable=False, index=True
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id"), nullable=False, index=True
    )
    
    batch_number: Mapped[str] = mapped_column(String(100), nullable=False)
    manufacturing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    complaint_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity, name="severity_enum", create_type=False), nullable=False
    )
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus, name="complaintstatus_enum", create_type=False), 
        nullable=False, default=ComplaintStatus.UPLOADED
    )
    source: Mapped[ComplaintSource] = mapped_column(
        Enum(ComplaintSource, name="complaintsource_enum", create_type=False), 
        nullable=False, default=ComplaintSource.MANUAL
    )
    
    # TODO: In the future, this should reference Document.id 
    # e.g., document_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("documents.id"))
    uploaded_file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # AI Fields
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # We reuse the existing Severity enum for ai_risk to maintain consistency with the primary severity field
    ai_risk: Mapped[Optional[Severity]] = mapped_column(
        Enum(Severity, name="severity_enum", create_type=False), nullable=True
    )
    
    # ai_confidence is stored as a decimal (0.0 to 1.0)
    ai_confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        CheckConstraint("ai_confidence >= 0.0 AND ai_confidence <= 1.0", name="chk_ai_confidence_range"),
        nullable=True
    )
    
    ai_root_cause: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_capa: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Audit fields
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    customer: Mapped["Customer"] = relationship(back_populates="complaints")
    product: Mapped["Product"] = relationship(back_populates="complaints")
    creator: Mapped["User"] = relationship()

    def __repr__(self) -> str:
        return f"<Complaint id={self.id} complaint_number={self.complaint_number} status={self.status}>"
