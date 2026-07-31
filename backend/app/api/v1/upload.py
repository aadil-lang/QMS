
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.upload import ComplaintAnalysisResponse
from app.services.ai_pipeline import ai_pipeline_service
from app.services.upload_service import upload_service

router = APIRouter(prefix="/upload", tags=["Upload"])

@router.post(
    "",
    response_model=ComplaintAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload PDF and execute full AI analysis pipeline",
)
async def upload_document(
    file: UploadFile = File(...),
    product_name: str | None = Form(None),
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
        product_name=product_name,
        current_user=current_user,
        complaint_type_override=complaint_type
    )
