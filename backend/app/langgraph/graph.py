from langgraph.graph import StateGraph, START, END
from app.langgraph.state import ComplaintState
from app.langgraph.nodes import (
    extract_node,
    analyze_risk_node,
    root_cause_node,
    capa_node
)

def create_complaint_graph():
    # Initialize the graph
    workflow = StateGraph(ComplaintState)

    # Add nodes
    workflow.add_node("extract", extract_node)
    workflow.add_node("analyze_risk", analyze_risk_node)
    workflow.add_node("root_cause", root_cause_node)
    workflow.add_node("capa", capa_node)

    # Define edges (Sequential flow)
    workflow.add_edge(START, "extract")
    
    # Simple conditional routing could go here (e.g., if extraction failed, go to END)
    # For now, we rely on the nodes themselves checking for state["error"]
    workflow.add_edge("extract", "analyze_risk")
    workflow.add_edge("analyze_risk", "root_cause")
    workflow.add_edge("root_cause", "capa")
    workflow.add_edge("capa", END)

    # Compile the graph
    # Checkpointer can be added here for persistence, but we persist to our Postgres DB via the service
    return workflow.compile()

complaint_graph = create_complaint_graph()
