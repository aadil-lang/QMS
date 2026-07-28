import pytest
import pytest_asyncio
from unittest.mock import patch, MagicMock, AsyncMock

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.nodes.risk import risk_node
from app.schemas.ai_responses import RiskAssessmentResponse
from app.models.complaint import Severity

@pytest.fixture
def mock_state():
    return ComplaintState(
        complaint_fields=ExtractionSchema(
            complaint_type="Adverse Event",
            description="Patient felt dizzy after taking the medication.",
            severity="HIGH",
            batch_number="B123",
            manufacturing_date="2023-01-01",
            expiry_date="2025-01-01"
        )
    )

@pytest.fixture
def mock_ai_client():
    with patch("app.langgraph.nodes.risk.get_ai_client") as mock_get_client:
        client_instance = AsyncMock()
        mock_get_client.return_value = client_instance
        yield client_instance

@pytest.mark.asyncio
async def test_risk_node_success(mock_state, mock_ai_client):
    mock_ai_client.generate_structured.return_value = RiskAssessmentResponse(
        risk_level=Severity.HIGH,
        reasoning="Dizziness is a severe adverse event.",
        confidence=0.9
    )

    result = await risk_node(mock_state)

    assert result.get("errors") is None
    assert result["risk_response"].risk_level == Severity.HIGH
    assert result["risk_response"].reasoning == "Dizziness is a severe adverse event."
    assert result["risk_response"].confidence == 0.9

@pytest.mark.asyncio
async def test_risk_node_validation_error(mock_state, mock_ai_client):
    from pydantic import ValidationError
    
    mock_ai_client.generate_structured.side_effect = ValidationError.from_exception_data(
        title="RiskAssessmentResponse", line_errors=[]
    )

    result = await risk_node(mock_state)

    assert "errors" in result
    assert len(result["errors"]) == 1
    assert "Risk validation failed" in result["errors"][0]
    
@pytest.mark.asyncio
async def test_risk_node_skips_if_previous_errors():
    state = ComplaintState(errors=["Previous error"])
    result = await risk_node(state)
    assert result == {}
