import pytest

from app.langgraph.nodes.human_review import human_review_node
from app.langgraph.state import ComplaintState, ExtractionSchema
from app.models.complaint import Severity
from app.schemas.ai_responses import (
    CAPAResponse,
    RiskAssessmentResponse,
    RootCauseResponse,
)


def create_valid_state():
    return ComplaintState(
        complaint_fields=ExtractionSchema(
            complaint_type="Adverse Event",
            description="Patient felt dizzy.",
            severity="MEDIUM",
            batch_number="B123",
            manufacturing_date="2023-01-01",
            expiry_date="2025-01-01"
        ),
        risk_response=RiskAssessmentResponse(
            risk_level=Severity.MEDIUM,
            confidence=0.9,
            reasoning="Moderate risk."
        ),
        root_cause_response=RootCauseResponse(
            probable_root_causes=["Unknown"],
            reasoning="Unknown",
            confidence=0.85
        ),
        capa_response=CAPAResponse(
            corrective_actions=["Monitor"],
            preventive_actions=["Review docs"],
            reasoning="Standard procedure."
        )
    )

@pytest.mark.asyncio
async def test_human_review_success():
    state = create_valid_state()
    result = await human_review_node(state)
    
    response = result["human_review_response"]
    assert not response.needs_human_review
    assert response.review_reason is None
    assert response.review_priority is None

@pytest.mark.asyncio
async def test_human_review_existing_errors():
    state = create_valid_state()
    state = state.model_copy(update={"errors": ["Some API timeout occurred"]})
    
    result = await human_review_node(state)
    response = result["human_review_response"]
    
    assert response.needs_human_review
    assert "errors during processing" in response.review_reason
    assert response.review_priority == Severity.HIGH

@pytest.mark.asyncio
async def test_human_review_missing_fields():
    state = create_valid_state()
    state = state.model_copy(update={"complaint_fields": None})
    
    result = await human_review_node(state)
    response = result["human_review_response"]
    
    assert response.needs_human_review
    assert "Missing extracted complaint fields" in response.review_reason
    assert response.review_priority == Severity.HIGH

@pytest.mark.asyncio
async def test_human_review_critical_risk():
    state = create_valid_state()
    state.risk_response.risk_level = Severity.CRITICAL
    
    result = await human_review_node(state)
    response = result["human_review_response"]
    
    assert response.needs_human_review
    assert "CRITICAL" in response.review_reason
    assert response.review_priority == Severity.CRITICAL

@pytest.mark.asyncio
async def test_human_review_low_confidence_risk():
    state = create_valid_state()
    state.risk_response.confidence = 0.5
    
    result = await human_review_node(state)
    response = result["human_review_response"]
    
    assert response.needs_human_review
    assert "Low AI confidence" in response.review_reason
    assert response.review_priority == Severity.MEDIUM

@pytest.mark.asyncio
async def test_human_review_empty_capa():
    state = create_valid_state()
    state.capa_response.corrective_actions = []
    
    result = await human_review_node(state)
    response = result["human_review_response"]
    
    assert response.needs_human_review
    assert "Empty corrective" in response.review_reason
    assert response.review_priority == Severity.MEDIUM
