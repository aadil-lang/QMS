import logging
import fitz  # PyMuPDF
from app.langgraph.state import ComplaintState

logger = logging.getLogger(__name__)

def extract_text_node(state: ComplaintState) -> ComplaintState:
    """Extracts raw text from PDF bytes."""
    logger.info("Executing extract_text_node")
    pdf_bytes = state.get("pdf_bytes")
    if not pdf_bytes:
        state["error"] = "No PDF bytes provided."
        return state

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        if doc.is_encrypted:
            state["error"] = "Encrypted PDFs are not supported."
            return state

        extracted_text = []
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            if text:
                extracted_text.append(text)
        
        doc.close()
        
        full_text = "\n".join(extracted_text)
        if not full_text.strip():
            state["error"] = "The PDF contains no readable text."
            
        state["raw_text"] = full_text
    except fitz.FileDataError as e:
        logger.error(f"Failed to open PDF due to file data error: {e}")
        state["error"] = "Corrupted or invalid PDF file."
    except Exception as e:
        logger.error(f"Unexpected error opening PDF: {e}")
        state["error"] = f"Extraction error: {str(e)}"
        
    return state
