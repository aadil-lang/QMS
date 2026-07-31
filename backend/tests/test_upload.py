import uuid

import fitz  # PyMuPDF
import pytest
from fastapi import status

from app.core.dependencies import get_current_user
from app.main import app
from app.models.user import User, UserRole
from app.services.text_cleaner import text_cleaner

# --- Fixtures ---

@pytest.fixture(autouse=True)
def override_auth():
    app.dependency_overrides[get_current_user] = lambda: User(id=uuid.uuid4(), email="test@test.com", role=UserRole.QUALITY_MANAGER.value, is_active=True)
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def dummy_pdf_bytes():
    """Generates a valid in-memory PDF with some text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(fitz.Point(50, 50), "Test Document Line 1.\n\n\nTest Line 2.")
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes

@pytest.fixture
def empty_pdf_bytes():
    """Generates a valid but empty in-memory PDF (no text)."""
    doc = fitz.open()
    doc.new_page()
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes

# --- Text Cleaner Tests ---

def test_text_cleaner_normalizes_whitespace():
    raw_text = "This   is   a    test.\n\n\n\nIt has   too much space.\r\nAnd weird returns."
    cleaned = text_cleaner.clean(raw_text)
    
    assert "This is a test." in cleaned
    assert "It has too much space." in cleaned
    assert "\n\nIt has" in cleaned
    assert "\nAnd weird" not in cleaned  # Single newlines get merged or preserved based on rules
    # In our heuristic, single newlines get merged with a space
    assert "space. And weird" in cleaned

# --- API Route Tests ---

@pytest.mark.asyncio
async def test_upload_invalid_mime_type(client):
    # Pass a txt file
    files = {'file': ('test.txt', b'this is text', 'text/plain')}
    response = await client.post("/api/v1/upload", files=files)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "Only PDF files are allowed."

@pytest.mark.asyncio
async def test_upload_empty_file(client):
    files = {'file': ('test.pdf', b'', 'application/pdf')}
    response = await client.post("/api/v1/upload", files=files)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "The uploaded file is empty."

@pytest.mark.asyncio
async def test_upload_successful(client, dummy_pdf_bytes):
    files = {'file': ('test.pdf', dummy_pdf_bytes, 'application/pdf')}
    response = await client.post("/api/v1/upload", files=files)
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["success"] is True
    assert data["file"]["original_filename"] == "test.pdf"
    assert "complaint" in data

@pytest.mark.asyncio
async def test_upload_empty_pdf_content(client, empty_pdf_bytes):
    # This PDF is a valid file, but has no readable text
    files = {'file': ('empty.pdf', empty_pdf_bytes, 'application/pdf')}
    response = await client.post("/api/v1/upload", files=files)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "no readable text" in response.json()["detail"].lower()
