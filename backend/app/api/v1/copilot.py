import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.deps import get_ai_client
from app.db.session import get_db
from app.models.customer import Customer
from app.models.product import Product
from app.models.user import User
from app.schemas.copilot import (
    CopilotChatRequest,
    CopilotChatResponse,
    CopilotExtractResponse,
    CopilotExtractSchema,
)
from app.services.pdf_service import pdf_service
from app.services.upload_service import upload_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/copilot", tags=["Copilot"])

@router.post("/chat", response_model=CopilotChatResponse)
async def chat_with_copilot(
    request: CopilotChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Simple chat endpoint for the AI Copilot.
    """
    ai_client = get_ai_client()
    
    # We will just pass the entire chat history as the user prompt for now,
    # with a system prompt instructing the AI to act as a helpful Pharma QMS Copilot.
    
    system_prompt = (
        "You are Pharma AI Copilot, an intelligent assistant for a pharmaceutical Quality Management System. "
        "You help QA managers triage customer complaints, extract information from PDFs, and explain FDA risk guidelines. "
        "Keep your answers concise, professional, and helpful."
    )
    
    # Reconstruct conversation history into a single text block since GroqClient.generate 
    # currently only takes system_prompt and user_prompt.
    conversation = ""
    for msg in request.messages:
        conversation += f"{msg.role.capitalize()}: {msg.content}\n\n"
        
    conversation += "Assistant: "
    
    try:
        response_text = await ai_client.generate(
            system_prompt=system_prompt,
            user_prompt=conversation
        )
        return {"response": response_text.strip()}
    except Exception as e:
        logger.error(f"Error in copilot chat: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate AI response.")

@router.post("/extract", response_model=CopilotExtractResponse)
async def extract_from_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Extracts entities from a file (PDF) to auto-fill the complaint form.
    """
    # 1. Process upload
    try:
        _, file_meta = await upload_service.process_upload(file)
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=400, detail="File upload failed.")
        
    # 2. Extract raw text
    try:
        raw_text = pdf_service.extract_text(file_meta.storage_path)
        # Clean basic formatting
        raw_text = raw_text.replace("\x00", " ")
    except Exception as e:
        logger.error(f"Text extraction failed: {e}")
        raise HTTPException(status_code=400, detail="Could not read text from PDF.")
        
    # 3. LLM Extraction
    ai_client = get_ai_client()
    system_prompt = (
        "Extract the customer/hospital name, the product name, and a 1-sentence summary from this document."
    )
    
    try:
        extracted = await ai_client.generate_structured(
            system_prompt=system_prompt,
            user_prompt=raw_text[:8000], # limit context length
            schema=CopilotExtractSchema
        )
    except Exception as e:
        logger.error(f"LLM extraction failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to extract data using AI.")
        
    response = CopilotExtractResponse(
        customer_name=extracted.customer_name,
        product_name=extracted.product_name,
        summary=extracted.summary
    )
    
    # 4. Fuzzy match against DB
    if extracted.customer_name:
        # Simple ilike match for demo purposes
        cust_query = select(Customer).where(Customer.name.ilike(f"%{extracted.customer_name}%"))
        result = await db.execute(cust_query)
        cust = result.scalars().first()
        if cust:
            response.customer_id = cust.id
            
    if extracted.product_name:
        prod_query = select(Product).where(Product.name.ilike(f"%{extracted.product_name}%"))
        result = await db.execute(prod_query)
        prod = result.scalars().first()
        if prod:
            response.product_id = prod.id
            
    return response
