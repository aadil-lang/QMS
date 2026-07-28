import logging
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import User
from app.models.complaint import Complaint, ComplaintStatus, Severity, ComplaintSource
from app.services.pdf import pdf_extraction_service
from app.services.complaint import complaint_service
from app.langgraph.graph import complaint_graph
from app.schemas.complaint import ComplaintCreate

logger = logging.getLogger(__name__)

class AIPipelineService:
    @classmethod
    async def process_complaint_pdf(
        cls, 
        db: AsyncSession, 
        pdf_bytes: bytes, 
        customer_id: UUID, 
        product_id: UUID, 
        current_user: User
    ) -> Complaint:
        logger.info(f"Starting AI pipeline for customer {customer_id}, product {product_id}")
        
        # 1. Extract text using PyMuPDF
        pdf_text = pdf_extraction_service.extract_text_from_bytes(pdf_bytes)
        
        # 2. Run LangGraph Workflow
        initial_state = {
            "pdf_text": pdf_text,
            "extracted_data": None,
            "risk_analysis": None,
            "root_cause": None,
            "capa": None,
            "error": None
        }
        
        logger.info("Invoking LangGraph complaint_graph")
        final_state = complaint_graph.invoke(initial_state)
        
        if final_state.get("error"):
            logger.error(f"LangGraph failed: {final_state['error']}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI processing failed: {final_state['error']}"
            )
            
        ext_data = final_state.get("extracted_data")
        if not ext_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI failed to extract required data from the PDF."
            )
            
        # Parse Dates safely
        mfg_date = datetime.now().date()
        exp_date = datetime.now().date()
        try:
            mfg_date = datetime.strptime(ext_data.manufacturing_date, "%Y-%m-%d").date()
        except ValueError:
            pass
            
        try:
            exp_date = datetime.strptime(ext_data.expiry_date, "%Y-%m-%d").date()
        except ValueError:
            pass

        # Ensure Severity maps correctly
        severity_mapping = {
            "LOW": Severity.LOW,
            "MEDIUM": Severity.MEDIUM,
            "HIGH": Severity.HIGH,
            "CRITICAL": Severity.CRITICAL
        }
        severity_val = severity_mapping.get(ext_data.severity.upper(), Severity.MEDIUM)

        # 3. Create Complaint Record via existing service
        complaint_in = ComplaintCreate(
            customer_id=customer_id,
            product_id=product_id,
            batch_number=ext_data.batch_number[:100],  # safety truncation
            manufacturing_date=mfg_date,
            expiry_date=exp_date,
            complaint_type=ext_data.complaint_type[:100],
            description=ext_data.description,
            severity=severity_val,
            source=ComplaintSource.PDF
        )
        
        # We save this to the DB using our service (generates sequence, sets status to UPLOADED)
        complaint = await complaint_service.create_complaint(db, complaint_in, current_user)
        
        # 4. Patch with AI generated fields
        complaint.status = ComplaintStatus.AI_ANALYZED
        
        # Risk analysis parsing
        risk_data = final_state.get("risk_analysis", {})
        if isinstance(risk_data, dict):
            complaint.ai_risk = risk_data.get("risk", str(risk_data))[:100]
            try:
                complaint.ai_confidence = float(risk_data.get("confidence", 0.0))
            except (ValueError, TypeError):
                complaint.ai_confidence = 0.0
        else:
            complaint.ai_risk = str(risk_data)[:100]
            
        complaint.ai_summary = "AI Extracted successfully."
        complaint.ai_root_cause = final_state.get("root_cause")
        complaint.ai_capa = final_state.get("capa")
        
        db.add(complaint)
        await db.commit()
        await db.refresh(complaint)
        
        logger.info(
            "AI pipeline completed", 
            extra={"complaint": complaint.complaint_number, "user": str(current_user.id)}
        )
        
        return complaint

ai_pipeline_service = AIPipelineService()
