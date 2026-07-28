from typing import Annotated, Optional, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.models.complaint import ComplaintSource, ComplaintStatus, Severity
from app.schemas.complaint import (
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintStatusUpdate,
    ComplaintUpdate,
)
from app.services.complaint import complaint_service
from app.services.ai_pipeline import ai_pipeline_service

router = APIRouter(prefix="/complaints", tags=["Complaints"])

@router.post(
    "/upload",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF complaint for AI processing",
)
async def upload_complaint(
    customer_id: UUID = Form(...),
    product_id: UUID = Form(...),
    file: UploadFile = File(...),
    db: Annotated[AsyncSession, Depends(get_db)] = Depends(get_db),
    current_user: CurrentUser,
) -> Any:
    """
    Upload a complaint PDF. The AI pipeline will extract structured data, 
    analyze risk, determine root causes, and recommend CAPA.
    """
    pdf_bytes = await file.read()
    complaint = await ai_pipeline_service.process_complaint_pdf(
        db=db,
        pdf_bytes=pdf_bytes,
        customer_id=customer_id,
        product_id=product_id,
        current_user=current_user
    )
    return complaint

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new complaint",
)
async def create_complaint(
    payload: ComplaintCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Creates a new complaint.
    The complaint_number is generated automatically.
    """
    return await complaint_service.create_complaint(db, payload, current_user)


@router.get(
    "",
    response_model=ComplaintListResponse,
    summary="List and search complaints",
)
async def list_complaints(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    complaint_number: Optional[str] = None,
    product_id: Optional[UUID] = None,
    customer_id: Optional[UUID] = None,
    complaint_status: Optional[ComplaintStatus] = Query(None, alias="status"),
    severity: Optional[Severity] = None,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    sort_by: str = Query("created_at"),
    sort_desc: bool = Query(True),
):
    """
    Returns a paginated list of complaints.
    Supports filtering and sorting.
    """
    items, total = await complaint_service.list_complaints(
        db=db,
        complaint_number=complaint_number,
        product_id=product_id,
        customer_id=customer_id,
        status=complaint_status,
        severity=severity,
        page=page,
        size=size,
        sort_by=sort_by,
        sort_desc=sort_desc,
    )
    return ComplaintListResponse(
        items=items,
        total=total,
        page=page,
        size=size
    )


@router.get(
    "/{id}",
    response_model=ComplaintResponse,
    summary="Get a complaint by ID",
)
async def get_complaint(
    id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Retrieve a specific complaint by UUID.
    """
    return await complaint_service.get_complaint(db, id)


@router.put(
    "/{id}",
    response_model=ComplaintResponse,
    summary="Update a complaint",
)
async def update_complaint(
    id: UUID,
    payload: ComplaintUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Update complaint details.
    """
    return await complaint_service.update_complaint(db, id, payload, current_user)


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft delete a complaint",
)
async def delete_complaint(
    id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Soft-delete a complaint (Quality Managers only).
    """
    await complaint_service.delete_complaint(db, id, current_user)


@router.patch(
    "/{id}/status",
    response_model=ComplaintResponse,
    summary="Change complaint status",
)
async def change_status(
    id: UUID,
    payload: ComplaintStatusUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Update just the status of a complaint.
    Restricted to investigators and quality managers.
    """
    return await complaint_service.change_status(db, id, payload.status, current_user)
