from langgraph.graph import StateGraph, START, END
from app.langgraph.state import ComplaintState
from app.langgraph.nodes import (
    extract_node,
    validation_node,
    analyze_risk_node,
    summary_node,
    root_cause_node,
    capa_node
)

def create_complaint_graph():
    # Initialize the graph
    workflow = StateGraph(ComplaintState)

    # Add nodes
    workflow.add_node("extract", extract_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("analyze_risk", analyze_risk_node)
    workflow.add_node("summary", summary_node)
    workflow.add_node("root_cause", root_cause_node)
    workflow.add_node("capa", capa_node)

    # Define edges (Sequential flow)
    workflow.add_edge(START, "extract")
    workflow.add_edge("extract", "validation")
    workflow.add_edge("validation", "analyze_risk")
    workflow.add_edge("analyze_risk", "summary")
    workflow.add_edge("summary", "root_cause")
    workflow.add_edge("root_cause", "capa")
    workflow.add_edge("capa", END)

    # Compile the graph
    # Checkpointer can be added here for persistence, but we persist to our Postgres DB via the service
    return workflow.compile()

complaint_graph = create_complaint_graph()
