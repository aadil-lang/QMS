import logging
import re
from fastapi import HTTPException, status
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

class PDFExtractionService:
    @staticmethod
    def extract_text_from_bytes(pdf_bytes: bytes) -> str:
        """
        Extracts text from a PDF provided as bytes.
        - Preserves page order.
        - Normalizes whitespace.
        - Raises 400 for corrupted or unreadable PDFs.
        """
        try:
            # Open PDF from memory
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except fitz.FileDataError as e:
            logger.error(f"Failed to open PDF due to file data error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted or invalid PDF file."
            )
        except Exception as e:
            logger.error(f"Unexpected error opening PDF: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not process the uploaded PDF file."
            )

        if doc.is_encrypted:
            logger.error("Uploaded PDF is encrypted.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Encrypted PDFs are not supported."
            )

        extracted_text = []
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            if text:
                extracted_text.append(text)
        
        doc.close()

        full_text = "\n".join(extracted_text)

        # Normalize whitespace and remove excessive line breaks
        # 1. Replace 3+ consecutive newlines with exactly 2 newlines
        full_text = re.sub(r'\n{3,}', '\n\n', full_text)
        # 2. Strip leading/trailing whitespaces
        full_text = full_text.strip()

        if not full_text:
            logger.warning("PDF text extraction resulted in empty text.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The PDF contains no readable text."
            )

        return full_text

pdf_extraction_service = PDFExtractionService()
