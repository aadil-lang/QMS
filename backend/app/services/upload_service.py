import os
import uuid
import logging
import aiofiles
from datetime import datetime
from fastapi import UploadFile, HTTPException, status

from app.schemas.upload import UploadResponse, FileMetadata
from app.services.pdf_service import pdf_service
from app.services.text_cleaner import text_cleaner

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "storage", "uploads")
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

class UploadService:
    @staticmethod
    async def process_upload(file: UploadFile) -> UploadResponse:
        logger.info(f"Upload started for file: {file.filename}")
        
        # 1. Validate MIME type
        if file.content_type != "application/pdf":
            logger.error(f"Invalid MIME type: {file.content_type}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed."
            )
            
        # 2. Validate file size and read bytes
        file_bytes = await file.read()
        file_size = len(file_bytes)
        
        if file_size == 0:
            logger.error("Uploaded file is empty.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty."
            )
            
        if file_size > MAX_FILE_SIZE:
            logger.error(f"File size {file_size} exceeds maximum {MAX_FILE_SIZE}.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File size exceeds the 20MB limit."
            )
            
        # 3. Store file locally
        file_id = uuid.uuid4()
        extension = os.path.splitext(file.filename)[1] if file.filename else ".pdf"
        storage_filename = f"{file_id}{extension}"
        storage_path = os.path.join(UPLOAD_DIR, storage_filename)
        
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
        try:
            async with aiofiles.open(storage_path, 'wb') as f:
                await f.write(file_bytes)
            logger.info(f"File successfully saved to {storage_path}")
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while saving the file."
            )
            
        # 4. Extract Text
        logger.info("Initiating PDF text extraction.")
        # PDFService requires a filepath
        raw_text = pdf_service.extract_text(storage_path)
        
        # 5. Clean Text
        logger.info("Initiating text cleaning.")
        cleaned_text = text_cleaner.clean(raw_text)
        
        # TODO(LangGraph): In the future, we can call LangGraphPipeline.analyze(cleaned_text) here
        # or have the client call a separate endpoint with the extracted text / file_id.
        
        # 6. Construct Response
        metadata = FileMetadata(
            id=file_id,
            filename=storage_filename,
            original_filename=file.filename or "unknown.pdf",
            mime_type=file.content_type,
            size=file_size,
            storage_path=storage_path,
            uploaded_at=datetime.utcnow()
        )
        
        logger.info(f"Upload and processing completed successfully for {file_id}.")
        
        return UploadResponse(
            success=True,
            file=metadata,
            text=cleaned_text
        )

upload_service = UploadService()
