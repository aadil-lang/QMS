from fastapi import APIRouter, File, UploadFile, status

from app.schemas.upload import UploadResponse
from app.services.upload_service import upload_service

router = APIRouter(prefix="/upload", tags=["Upload"])

@router.post(
    "",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and process a generic document",
)
async def upload_document(file: UploadFile = File(...)):
    """
    Uploads a PDF file, validates it, stores it, extracts and cleans the text.
    The extracted text is prepared for future downstream AI processing.
    """
    return await upload_service.process_upload(file)
