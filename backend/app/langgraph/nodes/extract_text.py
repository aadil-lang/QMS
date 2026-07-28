import logging
import fitz  # PyMuPDF
from app.langgraph.state import ComplaintState
from typing import Any, Dict

logger = logging.getLogger(__name__)

async def extract_text_node(state: ComplaintState) -> Dict[str, Any]:
    """Extracts raw text from PDF file."""
    logger.info("Executing extract_text_node")
    file_path = state.uploaded_file_path
    if not file_path:
        return {"errors": ["No PDF file path provided."]}

    try:
        with fitz.open(file_path) as doc:
            if doc.is_encrypted:
                return {"errors": ["Encrypted PDFs are not supported."]}
    
            extracted_text = []
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text:
                    extracted_text.append(text)
        
        full_text = "\n".join(extracted_text)
        if not full_text.strip():
            return {"errors": ["The PDF contains no readable text."]}
            
        return {"document_text": full_text}
    except fitz.FileDataError as e:
        logger.error(f"Failed to open PDF due to file data error: {e}")
        return {"errors": ["Corrupted or invalid PDF file."]}
    except Exception as e:
        logger.error(f"Unexpected error opening PDF: {e}")
        return {"errors": [f"Extraction error: {str(e)}"]}
