import pytest
import pytest_asyncio
import json
from unittest.mock import patch, MagicMock, AsyncMock

from pydantic import ValidationError
from groq import APITimeoutError

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.nodes.root_cause import root_cause_node
from app.schemas.ai_responses import SummaryResponse, RiskAssessmentResponse, RootCauseResponse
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
        summary_response=SummaryResponse(
            summary="Patient felt dizzy after using batch B123. This is high risk."
        )
    )

@pytest.fixture
def mock_ai_client():
    with patch("app.langgraph.nodes.root_cause.get_ai_client") as mock_get_client:
        client_instance = AsyncMock()
        mock_get_client.return_value = client_instance
        yield client_instance

@pytest.mark.asyncio
async def test_root_cause_node_success(mock_state, mock_ai_client):
    mock_ai_client.generate_structured.return_value = RootCauseResponse(
        probable_root_causes=["Possible contamination"],
        reasoning="Inferred from similar batch reports.",
        confidence=0.85
    )

    result = await root_cause_node(mock_state)

    assert result.get("errors") is None
    assert result["root_cause_response"].probable_root_causes == ["Possible contamination"]
    
    # Verify the prompt contained the correctly extracted summary string
    call_kwargs = mock_ai_client.generate_structured.call_args.kwargs
    assert "Patient felt dizzy after using batch B123." in call_kwargs["user_prompt"]

@pytest.mark.asyncio
async def test_root_cause_node_timeout(mock_state, mock_ai_client):
    # Simulate a timeout from the Groq client
    mock_ai_client.generate_structured.side_effect = APITimeoutError(MagicMock())

    result = await root_cause_node(mock_state)

    assert "errors" in result
    assert len(result["errors"]) == 1
    assert "Root cause generation timed out" in result["errors"][0]

@pytest.mark.asyncio
async def test_root_cause_node_validation_error(mock_state, mock_ai_client):
    # Simulate the LLM returning something that breaks the Pydantic schema completely
    mock_ai_client.generate_structured.side_effect = ValidationError.from_exception_data(
        title="RootCauseResponse", line_errors=[]
    )

    result = await root_cause_node(mock_state)

    assert "errors" in result
    assert "Root cause validation failed" in result["errors"][0]

@pytest.mark.asyncio
async def test_root_cause_node_malformed_response(mock_state, mock_ai_client):
    # Simulate a JSON decoding failure raised as ValueError by AIClient
    mock_ai_client.generate_structured.side_effect = ValueError("Invalid structured response from LLM")

    result = await root_cause_node(mock_state)

    assert "errors" in result
    assert "Root cause parsing failed" in result["errors"][0]

@pytest.mark.asyncio
async def test_root_cause_node_skips_if_previous_errors():
    state = ComplaintState(errors=["Previous error"])
    result = await root_cause_node(state)
    assert result == {}
