import logging
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.complaint import Complaint, ComplaintStatus, Severity
from app.models.user import User
from app.repositories.complaint import complaint_repo
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate

logger = logging.getLogger(__name__)


class ComplaintService:
    @staticmethod
    async def _generate_complaint_number(db: AsyncSession) -> str:
        """
        Generate a complaint number in the format CC-000001.
        In a high-concurrency production system, a Postgres SEQUENCE is preferred.
        For this implementation, we query the max ID and increment.
        """
        # We query the highest complaint_number (string comparison works because format is fixed length)
        result = await db.execute(
            select(func.max(Complaint.complaint_number))
        )
        max_number = result.scalar()

        if not max_number:
            return "CC-000001"
        
        # Parse CC-000001 -> 1
        try:
            current_seq = int(max_number.split("-")[1])
            new_seq = current_seq + 1
            return f"CC-{new_seq:06d}"
        except (IndexError, ValueError):
            logger.error("Failed to parse complaint sequence, falling back to UUID based")
            import uuid
            return f"CC-{str(uuid.uuid4())[:6].upper()}"

    @classmethod
    async def create_complaint(
        cls, db: AsyncSession, obj_in: ComplaintCreate, current_user: User
    ) -> Complaint:
        logger.info(f"User {current_user.id} creating complaint for product {obj_in.product_id}")
        
        complaint_number = await cls._generate_complaint_number(db)
        
        complaint = await complaint_repo.create(
            db, 
            obj_in=obj_in, 
            complaint_number=complaint_number,
            created_by=current_user.id
        )
        
        logger.info(f"Complaint {complaint.complaint_number} created successfully.")
        return complaint

    @classmethod
    async def get_complaint(cls, db: AsyncSession, complaint_id: UUID) -> Complaint:
        complaint = await complaint_repo.get_by_id(db, id=complaint_id)
        if not complaint or complaint.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Complaint not found"
            )
        return complaint

    @classmethod
    async def update_complaint(
        cls, db: AsyncSession, complaint_id: UUID, obj_in: ComplaintUpdate, current_user: User
    ) -> Complaint:
        complaint = await cls.get_complaint(db, complaint_id)
        
        # Assuming only certain roles can update after creation, but for now allow owner or quality_manager
        if complaint.created_by != current_user.id and current_user.role == "viewer":
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this complaint."
            )

        updated_complaint = await complaint_repo.update(db, db_obj=complaint, obj_in=obj_in)
        logger.info(f"Complaint {updated_complaint.complaint_number} updated by {current_user.id}")
        return updated_complaint

    @classmethod
    async def delete_complaint(
        cls, db: AsyncSession, complaint_id: UUID, current_user: User
    ) -> Complaint:
        complaint = await cls.get_complaint(db, complaint_id)
        
        if current_user.role not in ["quality_manager"]:
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Quality Managers can delete complaints."
            )
             
        deleted = await complaint_repo.soft_delete(db, complaint)
        logger.info(f"Complaint {deleted.complaint_number} deleted by {current_user.id}")
        return deleted

    @classmethod
    async def change_status(
        cls, db: AsyncSession, complaint_id: UUID, new_status: ComplaintStatus, current_user: User
    ) -> Complaint:
        complaint = await cls.get_complaint(db, complaint_id)
        
        if current_user.role not in ["quality_manager", "investigator"]:
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to change complaint status."
            )
             
        # Simple state machine validation could go here
        if complaint.status == ComplaintStatus.CLOSED and new_status != ComplaintStatus.CLOSED:
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot reopen a closed complaint directly."
            )
             
        updated = await complaint_repo.change_status(db, complaint, new_status)
        logger.info(f"Complaint {updated.complaint_number} status changed to {new_status} by {current_user.id}")
        return updated

    @classmethod
    async def list_complaints(
        cls, 
        db: AsyncSession, 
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
        
        return await complaint_repo.search(
            db, 
            complaint_number=complaint_number,
            product_id=product_id,
            customer_id=customer_id,
            status=status,
            severity=severity,
            page=page,
            size=size,
            sort_by=sort_by,
            sort_desc=sort_desc
        )

complaint_service = ComplaintService()
