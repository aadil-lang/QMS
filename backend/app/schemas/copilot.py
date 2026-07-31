from uuid import UUID

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(..., description="Either 'user', 'assistant', or 'system'")
    content: str

class CopilotChatRequest(BaseModel):
    messages: list[ChatMessage]

class CopilotChatResponse(BaseModel):
    response: str

class CopilotExtractSchema(BaseModel):
    """
    Schema used for instructing the LLM on what to extract from the raw text.
    """
    customer_name: str | None = Field(None, description="The name of the customer, hospital, or organization.")
    product_name: str | None = Field(None, description="The name of the pharmaceutical product or device.")
    summary: str | None = Field(None, description="A brief 1-sentence summary of the complaint.")

class CopilotExtractResponse(BaseModel):
    customer_id: UUID | None = None
    customer_name: str | None = None
    product_id: UUID | None = None
    product_name: str | None = None
    summary: str | None = None
