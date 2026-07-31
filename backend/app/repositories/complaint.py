from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.complaint import Complaint, ComplaintStatus, Severity
from app.repositories.base import BaseRepository
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate


class ComplaintRepository(BaseRepository[Complaint, ComplaintCreate, ComplaintUpdate]):
    def __init__(self):
        super().__init__(Complaint)

    async def get_by_complaint_number(self, db: AsyncSession, complaint_number: str) -> Complaint | None:
        result = await db.execute(
            select(Complaint).where(Complaint.complaint_number == complaint_number)
        )
        return result.scalar_one_or_none()

    async def create(
        self, db: AsyncSession, *, obj_in: ComplaintCreate, **kwargs
    ) -> Complaint:
        obj_in_data = obj_in.model_dump()
        
        # Remove customer/product virtual fields
        virtual_fields = ['customer_name', 'customer_email', 'customer_phone', 'customer_organization', 'customer_address', 'product_name']
        for field in virtual_fields:
            obj_in_data.pop(field, None)
            
        obj_in_data.update(kwargs)
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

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
        complaint_number: str | None = None,
        product_id: UUID | None = None,
        customer_id: UUID | None = None,
        status: ComplaintStatus | None = None,
        severity: Severity | None = None,
        page: int = 1,
        size: int = 50,
        sort_by: str = "created_at",
        sort_desc: bool = True
    ) -> tuple[list[Complaint], int]:
        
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
