import pytest
import pytest_asyncio
import json
from unittest.mock import patch, MagicMock, AsyncMock

from pydantic import ValidationError
from groq import APITimeoutError

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.nodes.summary import summary_node
from app.schemas.ai_responses import SummaryResponse, RiskAssessmentResponse, CAPAResponse
from app.models.complaint import Severity

@pytest.fixture
def mock_state():
    return ComplaintState(
        complaint_fields=ExtractionSchema(
            complaint_type="Adverse Event",
            description="Patient felt dizzy.",
            severity="HIGH",
            batch_number="B123",
            manufacturing_date="2023-01-01",
            expiry_date="2025-01-01"
        ),
        risk_response=RiskAssessmentResponse(
            risk_level=Severity.HIGH,
            confidence=0.9,
            reasoning="High risk due to dizziness."
        ),
        capa_response=CAPAResponse(
            corrective_actions=["Recall batch"],
            preventive_actions=["Update formula"],
            reasoning="Required to prevent further issues."
        )
    )

@pytest.fixture
def mock_ai_client():
    with patch("app.langgraph.nodes.summary.get_ai_client") as mock_get_client:
        client_instance = AsyncMock()
        mock_get_client.return_value = client_instance
        yield client_instance

@pytest.mark.asyncio
async def test_summary_node_success(mock_state, mock_ai_client):
    mock_ai_client.generate_structured.return_value = SummaryResponse(
        summary="The patient experienced dizziness after taking batch B123. High risk."
    )

    result = await summary_node(mock_state)

    assert result.get("errors") is None
    assert result["summary_response"].summary == "The patient experienced dizziness after taking batch B123. High risk."
    
    # Verify the prompt contained the correctly joined CAPA strings
    call_kwargs = mock_ai_client.generate_structured.call_args.kwargs
    assert "Corrective: Recall batch" in call_kwargs["user_prompt"]
    assert "Preventive: Update formula" in call_kwargs["user_prompt"]

@pytest.mark.asyncio
async def test_summary_node_timeout(mock_state, mock_ai_client):
    # Simulate a timeout from the Groq client
    mock_ai_client.generate_structured.side_effect = APITimeoutError(MagicMock())

    result = await summary_node(mock_state)

    assert "errors" in result
    assert len(result["errors"]) == 1
    assert "Summary generation timed out" in result["errors"][0]

@pytest.mark.asyncio
async def test_summary_node_validation_error(mock_state, mock_ai_client):
    # Simulate the LLM returning something that breaks the Pydantic schema completely
    mock_ai_client.generate_structured.side_effect = ValidationError.from_exception_data(
        title="SummaryResponse", line_errors=[]
    )

    result = await summary_node(mock_state)

    assert "errors" in result
    assert "Summary validation failed" in result["errors"][0]

@pytest.mark.asyncio
async def test_summary_node_malformed_response(mock_state, mock_ai_client):
    # Simulate a JSON decoding failure raised as ValueError by AIClient
    mock_ai_client.generate_structured.side_effect = ValueError("Invalid structured response from LLM")

    result = await summary_node(mock_state)

    assert "errors" in result
    assert "Summary parsing failed" in result["errors"][0]

@pytest.mark.asyncio
async def test_summary_node_skips_if_previous_errors():
    state = ComplaintState(errors=["Previous error"])
    result = await summary_node(state)
    assert result == {}
