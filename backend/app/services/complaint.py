import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.complaint import Complaint, ComplaintStatus, Severity
from app.models.user import User
from app.repositories.complaint import complaint_repo
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate

logger = logging.getLogger(__name__)


class ComplaintService:
    @staticmethod
    async def _generate_complaint_number(db: AsyncSession) -> str:
        """
        Generate a complaint number in the format CC-000001 using PostgreSQL sequence.
        """
        try:
            result = await db.execute(text("SELECT nextval('complaint_number_seq')"))
            seq_val = result.scalar()
            return f"CC-{seq_val:06d}"
        except Exception as e:
            logger.error(f"Failed to generate sequence, falling back to UUID based: {e}")
            import uuid
            return f"CC-{str(uuid.uuid4())[:6].upper()}"

    @classmethod
    async def create_complaint(
        cls, db: AsyncSession, obj_in: ComplaintCreate, current_user: User
    ) -> Complaint:
        logger.info(
            "Creating complaint",
            extra={
                "user": str(current_user.id),
                "product": str(obj_in.product_name)
            }
        )
        
        complaint_number = await cls._generate_complaint_number(db)
        
        from app.services.product_service import product_service
        product_id = await product_service.resolve_or_create_product(
            db=db,
            name=obj_in.product_name
        )
        
        from app.services.customer_service import customer_service
        customer_id = await customer_service.resolve_or_create_customer(
            db=db,
            name=obj_in.customer_name,
            email=obj_in.customer_email,
            phone=obj_in.customer_phone,
            organization=obj_in.customer_organization,
            address=obj_in.customer_address
        )
        
        obj_data = obj_in.model_dump(exclude={
            'customer_name', 'customer_email', 'customer_phone', 
            'customer_organization', 'customer_address', 'product_name'
        })
        obj_data['product_id'] = product_id
        
        # NOTE: We construct obj_in again without excluded fields for the repo, OR just pass obj_data
        # Actually repo.create might expect a pydantic model, but since we modify IDs we pass them kwargs.
        
        complaint = await complaint_repo.create(
            db, 
            obj_in=obj_in,
            complaint_number=complaint_number,
            created_by=current_user.id,
            customer_id=customer_id,
            product_id=product_id
        )
        
        logger.info(
            "Complaint created",
            extra={
                "complaint": complaint.complaint_number,
                "user": str(current_user.id)
            }
        )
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
        
        if complaint.created_by != current_user.id and current_user.role == "viewer":
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this complaint."
            )

        update_data = obj_in.model_dump(exclude_unset=True)
        
        # If any customer field is being updated, we resolve the customer again
        customer_fields = ['customer_name', 'customer_email', 'customer_phone', 'customer_organization', 'customer_address']
        if any(f in update_data for f in customer_fields):
            from app.services.customer_service import customer_service
            # Merge with existing data if some fields aren't provided in the patch
            customer_id = await customer_service.resolve_or_create_customer(
                db=db,
                name=update_data.get('customer_name') or complaint.customer.name,
                email=update_data.get('customer_email') or complaint.customer.email,
                phone=update_data.get('customer_phone') or complaint.customer.phone,
                organization=update_data.get('customer_organization') or complaint.customer.organization,
                address=update_data.get('customer_address') or complaint.customer.address
            )
            update_data['customer_id'] = customer_id
            
        for f in customer_fields:
            update_data.pop(f, None)
            
        if 'product_name' in update_data:
            from app.services.product_service import product_service
            product_id = await product_service.resolve_or_create_product(
                db=db,
                name=update_data['product_name'] or complaint.product.name
            )
            update_data['product_id'] = product_id
            update_data.pop('product_name')

        updated_complaint = await complaint_repo.update(db, db_obj=complaint, obj_in=update_data)
        logger.info(
            "Complaint updated",
            extra={
                "complaint": updated_complaint.complaint_number,
                "user": str(current_user.id)
            }
        )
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
        logger.info(
            "Complaint deleted",
            extra={
                "complaint": deleted.complaint_number,
                "user": str(current_user.id)
            }
        )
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
        logger.info(
            "Complaint status changed",
            extra={
                "complaint": updated.complaint_number,
                "status": new_status,
                "user": str(current_user.id)
            }
        )
        return updated

    @classmethod
    async def list_complaints(
        cls, 
        db: AsyncSession, 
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
