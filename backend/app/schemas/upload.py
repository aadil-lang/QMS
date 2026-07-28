from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel

class FileMetadata(BaseModel):
    id: UUID
    filename: str
    original_filename: str
    mime_type: str
    size: int
    storage_path: str
    uploaded_at: datetime

class UploadResponse(BaseModel):
    success: bool
    file: FileMetadata
    text: str
