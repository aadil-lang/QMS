from typing import Optional, Tuple
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import select, and_, or_, func, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.complaint import Complaint, ComplaintStatus, Severity
from app.repositories.base import BaseRepository
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate


class ComplaintRepository(BaseRepository[Complaint, ComplaintCreate, ComplaintUpdate]):
    def __init__(self):
        super().__init__(Complaint)

    async def get_by_complaint_number(self, db: AsyncSession, complaint_number: str) -> Optional[Complaint]:
        result = await db.execute(
            select(Complaint).where(Complaint.complaint_number == complaint_number)
        )
        return result.scalar_one_or_none()

    async def change_status(
        self, db: AsyncSession, db_obj: Complaint, new_status: ComplaintStatus
    ) -> Complaint:
        db_obj.status = new_status
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def soft_delete(self, db: AsyncSession, db_obj: Complaint) -> Complaint:
        db_obj.deleted_at = datetime.now(timezone.utc)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def search(
        self,
        db: AsyncSession,
        *,
        complaint_number: Optional[str] = None,
        product_id: Optional[UUID] = None,
        customer_id: Optional[UUID] = None,
        status: Optional[ComplaintStatus] = None,
        severity: Optional[Severity] = None,
        page: int = 1,
        size: int = 50,
        sort_by: str = "created_at",
        sort_desc: bool = True
    ) -> Tuple[list[Complaint], int]:
        
        # Base query excluding soft-deleted items
        base_query = select(Complaint).where(Complaint.deleted_at.is_(None))
        
        # Apply filters
        if complaint_number:
            base_query = base_query.where(Complaint.complaint_number.ilike(f"%{complaint_number}%"))
        if product_id:
            base_query = base_query.where(Complaint.product_id == product_id)
        if customer_id:
            base_query = base_query.where(Complaint.customer_id == customer_id)
        if status:
            base_query = base_query.where(Complaint.status == status)
        if severity:
            base_query = base_query.where(Complaint.severity == severity)
            
        # Total count
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar_one()

        ALLOWED_SORT_FIELDS = {
            "created_at",
            "complaint_number",
            "severity",
            "status"
        }

        # Sorting
        if sort_by not in ALLOWED_SORT_FIELDS:
            sort_by = "created_at"
            
        sort_column = getattr(Complaint, sort_by)
        if sort_desc:
            base_query = base_query.order_by(desc(sort_column))
        else:
            base_query = base_query.order_by(asc(sort_column))
            
        # Pagination
        offset = (page - 1) * size
        base_query = base_query.offset(offset).limit(size)
        
        result = await db.execute(base_query)
        items = list(result.scalars().all())
        
        return items, total

complaint_repo = ComplaintRepository()
