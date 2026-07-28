from typing import TypedDict, Optional, Dict, Any
from pydantic import BaseModel, Field

class ExtractionSchema(BaseModel):
    """Structured output expected from the PDF extraction."""
    complaint_type: str = Field(description="The category or type of the complaint.")
    description: str = Field(description="Detailed description of the issue or complaint.")
    severity: str = Field(description="Assessed severity (LOW, MEDIUM, HIGH, CRITICAL).")
    batch_number: str = Field(description="The batch or lot number associated with the product.")
    manufacturing_date: str = Field(description="Manufacturing date in YYYY-MM-DD format.")
    expiry_date: str = Field(description="Expiry date in YYYY-MM-DD format.")
    customer_id: Optional[str] = Field(None, description="UUID of the customer if identified.")
    product_id: Optional[str] = Field(None, description="UUID of the product if identified.")

class ComplaintState(TypedDict):
    """The state dictionary passed between LangGraph nodes."""
    pdf_bytes: Optional[bytes]
    raw_text: Optional[str]
    clean_text: Optional[str]
    extracted_data: Optional[ExtractionSchema]
    validation_results: Optional[Dict[str, Any]]
    risk_analysis: Optional[Dict[str, Any]]
    summary: Optional[str]
    root_cause: Optional[str]
    capa: Optional[str]
    error: Optional[str]
