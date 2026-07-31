import logging

import fitz  # PyMuPDF
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

class PDFService:
    @staticmethod
    def extract_text(file_path: str) -> str:
        """
        Extracts text from every page of a PDF file using PyMuPDF.
        Preserves page order and returns a single string.
        """
        logger.info(f"Extracting text from PDF: {file_path}")
        
        try:
            doc = fitz.open(file_path)
            
            if doc.is_encrypted:
                doc.close()
                logger.error("Failed to process encrypted PDF.")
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
            
            if not extracted_text:
                logger.error("PDF contains no readable text.")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The PDF contains no readable text or is empty."
                )

            full_text = "\n".join(extracted_text)
            logger.info(f"Successfully extracted {len(full_text)} characters across {len(extracted_text)} pages.")
            return full_text
            
        except fitz.FileDataError as e:
            logger.error(f"File data error (corrupted PDF): {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted or invalid PDF file."
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during PDF extraction: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred during PDF text extraction."
            )

pdf_service = PDFService()
