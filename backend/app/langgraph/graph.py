from langgraph.graph import StateGraph, START, END
from app.langgraph.state import ComplaintState
from app.langgraph.nodes import (
    extract_text_node,
    clean_text_node,
    extract_fields_node,
    validate_node,
    risk_node,
    summary_node,
    root_cause_node,
    capa_node,
    human_review_node
)

def create_complaint_graph():
    # Initialize the graph
    workflow = StateGraph(ComplaintState)

    # Add nodes
    workflow.add_node("extract_text", extract_text_node)
    workflow.add_node("clean_text", clean_text_node)
    workflow.add_node("extract_fields", extract_fields_node)
    workflow.add_node("validate", validate_node)
    workflow.add_node("risk", risk_node)
    workflow.add_node("summary", summary_node)
    workflow.add_node("root_cause", root_cause_node)
    workflow.add_node("capa", capa_node)
    workflow.add_node("human_review", human_review_node)

    # Define edges (Sequential flow)
    # TODO(Parallelization): In the future, independent nodes can execute concurrently.
    # For example, after `validate`, the `risk` and `summary` nodes can be refactored 
    # to run in parallel if their prompt dependencies are decoupled.
    workflow.add_edge(START, "extract_text")
    workflow.add_edge("extract_text", "clean_text")
    workflow.add_edge("clean_text", "extract_fields")
    workflow.add_edge("extract_fields", "validate")
    workflow.add_edge("validate", "risk")
    workflow.add_edge("risk", "summary")
    workflow.add_edge("summary", "root_cause")
    workflow.add_edge("root_cause", "capa")
    workflow.add_edge("capa", "human_review")
    workflow.add_edge("human_review", END)

    # Compile the graph
    # Checkpointer can be added here for persistence (e.g. MemorySaver)
    return workflow.compile()

complaint_graph = create_complaint_graph()
