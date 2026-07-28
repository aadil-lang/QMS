from fastapi import APIRouter, File, UploadFile, status, Form, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.upload import ComplaintAnalysisResponse
from app.services.upload_service import upload_service
from app.services.ai_pipeline import ai_pipeline_service

router = APIRouter(prefix="/upload", tags=["Upload"])

@router.post(
    "",
    response_model=ComplaintAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload PDF and execute full AI analysis pipeline",
)
async def upload_document(
    file: UploadFile = File(...),
    customer_id: UUID = Form(...),
    product_id: UUID = Form(...),
    complaint_type: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Uploads a PDF complaint, extracts text, runs the LangGraph AI workflow, 
    and persists the results into the database synchronously.
    """
    # 1. Validate and save file locally (synchronous MVP logic)
    file_bytes, file_meta = await upload_service.process_upload(file)
    
    # 2. Run end-to-end AI workflow and DB persistence
    return await ai_pipeline_service.process_complaint_pdf(
        db=db,
        pdf_bytes=file_bytes,
        file_meta=file_meta,
        customer_id=customer_id,
        product_id=product_id,
        current_user=current_user,
        complaint_type_override=complaint_type
    )
