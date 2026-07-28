import logging
import re
from app.langgraph.state import ComplaintState
from typing import Any, Dict

logger = logging.getLogger(__name__)

async def clean_text_node(state: ComplaintState) -> Dict[str, Any]:
    """Normalizes whitespace and cleans raw text."""
    logger.info("Executing clean_text_node")
    if state.errors or not state.document_text:
        return {}

    raw = state.document_text
    
    # Normalize whitespace and remove excessive line breaks
    # Replace 3+ consecutive newlines with exactly 2 newlines
    clean = re.sub(r'\n{3,}', '\n\n', raw)
    # Strip leading/trailing whitespaces
    clean = clean.strip()

    return {"cleaned_text": clean}
