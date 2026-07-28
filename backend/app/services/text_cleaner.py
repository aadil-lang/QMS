import re
import logging

logger = logging.getLogger(__name__)

class TextCleaner:
    @staticmethod
    def clean(text: str) -> str:
        """
        Normalizes whitespace, removes excessive blank lines, replaces multiple spaces,
        and merges wrapped sentences while preserving paragraph breaks.
        """
        logger.info("Starting text cleaning process.")
        
        # 1. Normalize line endings
        cleaned = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # 2. Replace multiple spaces with a single space
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)
        
        # 3. Merge sentences wrapped across lines (heuristic: if line doesn't end with punctuation, merge)
        # This is a basic heuristic, it replaces single newlines not preceded by punctuation or double newlines with space.
        # To strictly preserve paragraphs, we consider 2+ newlines as a paragraph break.
        # A single newline is considered a wrap.
        
        # Temporarily encode paragraph breaks (2 or more newlines)
        cleaned = re.sub(r'\n{2,}', '<PARAGRAPH_BREAK>', cleaned)
        
        # Replace remaining single newlines with a space
        cleaned = cleaned.replace('\n', ' ')
        
        # Restore paragraph breaks
        cleaned = cleaned.replace('<PARAGRAPH_BREAK>', '\n\n')
        
        # 4. Clean up any resulting double spaces
        cleaned = re.sub(r' {2,}', ' ', cleaned)
        
        # 5. Trim leading and trailing whitespace
        cleaned = cleaned.strip()
        
        logger.info(f"Text cleaning completed. Length reduced from {len(text)} to {len(cleaned)}.")
        return cleaned

text_cleaner = TextCleaner()
