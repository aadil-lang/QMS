import pytest
from unittest.mock import patch, MagicMock

from app.langgraph.graph import complaint_graph
from app.langgraph.state import ComplaintState, ExtractionSchema
from app.schemas.ai_responses import ValidationResult

@pytest.fixture
def base_state():
    return ComplaintState(
        pdf_path="/fake/path.pdf",
        raw_text="Patient felt dizzy after taking Batch B123.",
        cleaned_text="patient felt dizzy batch b123",
        complaint_fields=ExtractionSchema(
            complaint_type="Adverse Event",
            description="Patient felt dizzy.",
            severity="HIGH",
            batch_number="B123",
            manufacturing_date="2023-01-01",
            expiry_date="2025-01-01"
        )
    )

@patch("app.langgraph.graph.extract_text_node")
@patch("app.langgraph.graph.clean_text_node")
@patch("app.langgraph.graph.extract_fields_node")
@patch("app.langgraph.graph.validate_node")
@patch("app.langgraph.graph.risk_node")
@patch("app.langgraph.graph.summary_node")
@patch("app.langgraph.graph.root_cause_node")
@patch("app.langgraph.graph.capa_node")
@patch("app.langgraph.graph.human_review_node")
@pytest.mark.asyncio
async def test_langgraph_routing_success(
    mock_hr, mock_capa, mock_rc, mock_summary, mock_risk, 
    mock_validate, mock_extract_fields, mock_clean, mock_extract,
    base_state
):
    """
    Tests that a successful validation routes through the entire AI reasoning chain.
    """
    # Simulate a successful validation node
    async def mock_validate_success(state):
        return {"validation_status": ValidationResult(status="pass", reasoning="All fields present.")}
    
    mock_extract.return_value = {}
    mock_clean.return_value = {}
    mock_extract_fields.return_value = {}
    mock_validate.side_effect = mock_validate_success
    mock_risk.return_value = {}
    mock_summary.return_value = {}
    mock_rc.return_value = {}
    mock_capa.return_value = {}
    mock_hr.return_value = {}

    final_state = await complaint_graph.ainvoke(base_state)

    # Ensure all AI reasoning nodes were hit
    mock_risk.assert_called_once()
    mock_summary.assert_called_once()
    mock_rc.assert_called_once()
    mock_capa.assert_called_once()
    mock_hr.assert_called_once()

@patch("app.langgraph.graph.extract_text_node")
@patch("app.langgraph.graph.clean_text_node")
@patch("app.langgraph.graph.extract_fields_node")
@patch("app.langgraph.graph.validate_node")
@patch("app.langgraph.graph.risk_node")
@patch("app.langgraph.graph.summary_node")
@patch("app.langgraph.graph.root_cause_node")
@patch("app.langgraph.graph.capa_node")
@patch("app.langgraph.graph.human_review_node")
@pytest.mark.asyncio
async def test_langgraph_routing_validation_failure(
    mock_hr, mock_capa, mock_rc, mock_summary, mock_risk, 
    mock_validate, mock_extract_fields, mock_clean, mock_extract,
    base_state
):
    """
    Tests that a failed validation skips AI reasoning and routes straight to human review.
    """
    # Simulate a failed validation node
    async def mock_validate_fail(state):
        return {"validation_status": ValidationResult(status="fail", reasoning="Missing batch number.")}
    
    mock_extract.return_value = {}
    mock_clean.return_value = {}
    mock_extract_fields.return_value = {}
    mock_validate.side_effect = mock_validate_fail
    
    # These should NOT be called
    mock_risk.return_value = {}
    mock_summary.return_value = {}
    mock_rc.return_value = {}
    mock_capa.return_value = {}
    
    mock_hr.return_value = {}

    final_state = await complaint_graph.ainvoke(base_state)

    # Ensure reasoning nodes were completely skipped
    mock_risk.assert_not_called()
    mock_summary.assert_not_called()
    mock_rc.assert_not_called()
    mock_capa.assert_not_called()
    
    # Ensure human review was hit directly
    mock_hr.assert_called_once()
