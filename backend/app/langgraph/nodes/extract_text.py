import logging
import fitz  # PyMuPDF
from app.langgraph.state import ComplaintState
from typing import Any, Dict

logger = logging.getLogger(__name__)

def extract_text_node(state: ComplaintState) -> Dict[str, Any]:
    """Extracts raw text from PDF bytes."""
    logger.info("Executing extract_text_node")
    pdf_bytes = state.uploaded_file
    if not pdf_bytes:
        return {"errors": ["No PDF bytes provided."]}

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        if doc.is_encrypted:
            return {"errors": ["Encrypted PDFs are not supported."]}

        extracted_text = []
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            if text:
                extracted_text.append(text)
        
        doc.close()
        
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
