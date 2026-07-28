import pytest
import pytest_asyncio
import json
from unittest.mock import patch, MagicMock, AsyncMock

from app.langgraph.state import ComplaintState, ExtractionSchema
from app.langgraph.nodes.risk import risk_node, RiskSchema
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
    # Mock LLM returning valid enum values
    mock_ai_client.generate_structured.return_value = RiskSchema(
        risk_level="HIGH",
        reasoning="Dizziness is a severe adverse event.",
        confidence=0.9
    )

    result = await risk_node(mock_state)

    assert result.get("errors") is None
    assert result["risk_level"] == Severity.HIGH
    assert result["reasoning"] == "Dizziness is a severe adverse event."
    assert result["confidence"] == 0.9

@pytest.mark.asyncio
async def test_risk_node_mixed_case(mock_state, mock_ai_client):
    # Test case insensitivity parsing (e.g. "Low", "medium")
    for raw_val, expected in [("Low", Severity.LOW), ("medium", Severity.MEDIUM), ("  CriTiCaL  ", Severity.CRITICAL)]:
        mock_ai_client.generate_structured.return_value = RiskSchema(
            risk_level=raw_val,
            reasoning="Test",
            confidence=1.0
        )
        
        result = await risk_node(mock_state)
        
        assert result.get("errors") is None
        assert result["risk_level"] == expected

@pytest.mark.asyncio
async def test_risk_node_invalid_enum(mock_state, mock_ai_client):
    # Test invalid string that cannot map to enum
    mock_ai_client.generate_structured.return_value = RiskSchema(
        risk_level="NOT_A_REAL_SEVERITY",
        reasoning="I hallucinated",
        confidence=0.8
    )

    result = await risk_node(mock_state)

    # Should trigger validation circuit breaker
    assert "errors" in result
    assert len(result["errors"]) == 1
    assert "Invalid risk_level" in result["errors"][0]
    assert "risk_level" not in result

@pytest.mark.asyncio
async def test_risk_node_pydantic_validation_error(mock_state, mock_ai_client):
    # If confidence is > 1.0, RiskSchema should throw ValidationError, but here
    # we simulate the error directly or mock a pydantic validation error raising
    
    # In reality, if generate_structured fails, ai_client raises the ValidationError
    # We will just simulate the ValueError caught in the try/except
    mock_ai_client.generate_structured.side_effect = ValueError("Confidence must be between 0.0 and 1.0")

    result = await risk_node(mock_state)

    assert "errors" in result
    assert len(result["errors"]) == 1
    assert "Risk validation failed" in result["errors"][0]

@pytest.mark.asyncio
async def test_risk_node_skips_if_previous_errors():
    # If state has errors, it should short-circuit and return empty dict
    state = ComplaintState(errors=["Previous error"])
    result = await risk_node(state)
    assert result == {}
