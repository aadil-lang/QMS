import pytest
import json
from unittest.mock import patch, MagicMock
from groq import APIConnectionError, APIError
from app.core.ai_client import GroqClient
from pydantic import BaseModel

class DummySchema(BaseModel):
    id: int
    name: str

@pytest.fixture
def groq_client():
    with patch("app.core.ai_client.Groq"):
        client = GroqClient(api_key="dummy", default_model="llama3-70b-8192")
        return client

def test_generate_unstructured(groq_client):
    # Mock response
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "Hello, world!"
    groq_client.client.chat.completions.create.return_value = mock_response

    result = groq_client.generate("System", "User")
    assert result == "Hello, world!"
    groq_client.client.chat.completions.create.assert_called_once()

def test_generate_structured(groq_client):
    # Mock response
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps({"id": 1, "name": "Test"})
    groq_client.client.chat.completions.create.return_value = mock_response

    result = groq_client.generate_structured("System", "User", schema=DummySchema)
    assert isinstance(result, DummySchema)
    assert result.id == 1
    assert result.name == "Test"

def test_generate_retry_on_connection_error(groq_client):
    # Mock the SDK to raise APIConnectionError on first two calls, then succeed
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "Success at last"
    
    # We must patch the Groq SDK's behavior to raise an error
    error = APIConnectionError(request=MagicMock())
    groq_client.client.chat.completions.create.side_effect = [error, error, mock_response]

    result = groq_client.generate("System", "User")
    assert result == "Success at last"
    assert groq_client.client.chat.completions.create.call_count == 3

def test_structured_json_decode_error_retries(groq_client):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps({"id": 1, "name": "Valid"})
    
    # Raise a JSONDecodeError by returning malformed text first
    malformed_response = MagicMock()
    malformed_response.choices[0].message.content = "{bad_json:"
    
    groq_client.client.chat.completions.create.side_effect = [malformed_response, mock_response]

    result = groq_client.generate_structured("System", "User", schema=DummySchema)
    assert isinstance(result, DummySchema)
    assert result.name == "Valid"
    assert groq_client.client.chat.completions.create.call_count == 2
