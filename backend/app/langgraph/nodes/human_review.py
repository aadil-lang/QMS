import logging
from app.langgraph.state import ComplaintState

logger = logging.getLogger(__name__)

def human_review_node(state: ComplaintState) -> ComplaintState:
    """
    Placeholder for human-in-the-loop review.
    If the graph is compiled with interrupt_before=["human_review"], 
    execution will pause here until manually resumed.
    """
    logger.info("Executing human_review_node (Pass-through)")
    # For now, it simply logs and passes the state along
    return state
