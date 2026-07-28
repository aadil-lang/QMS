import logging
import os
import tempfile
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import User
from app.models.complaint import Complaint, ComplaintStatus, Severity, ComplaintSource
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
        
        # 1. Write bytes to a temporary file to avoid State Bloat
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(pdf_bytes)
            tmp_file_path = tmp_file.name
            
        try:
            # 2. Run LangGraph Workflow async
            initial_state = {
                "uploaded_file_path": tmp_file_path
            }
            
            logger.info("Invoking LangGraph complaint_graph asynchronously")
            final_state = await complaint_graph.ainvoke(initial_state)
            
            if final_state.get("errors"):
                # Since errors is a list, join them for the log
                err_msg = "; ".join(final_state["errors"])
                logger.error(f"LangGraph failed: {err_msg}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"AI processing failed: {err_msg}"
                )
        finally:
            # Cleanup the temporary file
            if os.path.exists(tmp_file_path):
                os.remove(tmp_file_path)
            
        ext_data = final_state.get("complaint_fields")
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
        
        risk_resp = final_state.get("risk_response")
        if risk_resp:
            complaint.ai_risk = risk_resp.risk_level
            complaint.ai_confidence = float(risk_resp.confidence)
        else:
            complaint.ai_risk = None
            complaint.ai_confidence = 0.0
            
        summary_resp = final_state.get("summary_response")
        complaint.ai_summary = summary_resp.summary if summary_resp else None
        
        rc_resp = final_state.get("root_cause_response")
        if rc_resp and rc_resp.probable_root_causes:
            complaint.ai_root_cause = "Probable Root Causes:\n" + "\n".join(f"- {rc}" for rc in rc_resp.probable_root_causes)
            if rc_resp.reasoning:
                complaint.ai_root_cause += f"\n\nReasoning: {rc_resp.reasoning}"
        else:
            complaint.ai_root_cause = None
        
        capa_resp = final_state.get("capa_response")
        if capa_resp:
            capa_str = "Corrective Actions:\n" + "\n".join(f"- {c}" for c in capa_resp.corrective_actions)
            capa_str += "\n\nPreventive Actions:\n" + "\n".join(f"- {p}" for p in capa_resp.preventive_actions)
            if capa_resp.reasoning:
                capa_str += f"\n\nReasoning: {capa_resp.reasoning}"
            complaint.ai_capa = capa_str
        else:
            complaint.ai_capa = None
        
        db.add(complaint)
        await db.commit()
        await db.refresh(complaint)
        
        logger.info(
            "AI pipeline completed", 
            extra={"complaint": complaint.complaint_number, "user": str(current_user.id)}
        )
        
        return complaint

ai_pipeline_service = AIPipelineService()
