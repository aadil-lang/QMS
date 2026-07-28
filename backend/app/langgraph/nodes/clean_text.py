import logging
import re
from app.langgraph.state import ComplaintState

logger = logging.getLogger(__name__)

def clean_text_node(state: ComplaintState) -> ComplaintState:
    """Normalizes whitespace and cleans raw text."""
    logger.info("Executing clean_text_node")
    if state.get("error") or not state.get("raw_text"):
        return state

    raw = state["raw_text"]
    
    # Normalize whitespace and remove excessive line breaks
    # Replace 3+ consecutive newlines with exactly 2 newlines
    clean = re.sub(r'\n{3,}', '\n\n', raw)
    # Strip leading/trailing whitespaces
    clean = clean.strip()

    state["clean_text"] = clean
    return state
