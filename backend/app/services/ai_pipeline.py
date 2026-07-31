import logging
import os
import tempfile
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.langgraph.graph import complaint_graph
from app.models.complaint import ComplaintSource, ComplaintStatus, Severity
from app.models.user import User
from app.schemas.complaint import ComplaintCreate, ComplaintResponse
from app.schemas.upload import ComplaintAnalysisResponse, FileMetadata
from app.services.complaint import complaint_service

logger = logging.getLogger(__name__)

class AIPipelineService:
    @classmethod
    async def process_complaint_pdf(
        cls, 
        db: AsyncSession, 
        pdf_bytes: bytes, 
        file_meta: FileMetadata,
        product_name: str | None, 
        current_user: User,
        complaint_type_override: str | None = None
    ) -> ComplaintAnalysisResponse:
        logger.info(f"Starting AI pipeline for product: {product_name}")
            
        # 1. Write bytes to a temporary file for PyMuPDF
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(pdf_bytes)
            tmp_file_path = tmp_file.name
            
        try:
            # 2. Run LangGraph Workflow async
            initial_state = {
                "uploaded_file_path": tmp_file_path
            }
            
            logger.info("Invoking LangGraph complaint_graph synchronously")
            final_state = await complaint_graph.ainvoke(initial_state)
            
            if final_state.get("errors"):
                err_msg = "; ".join(final_state["errors"])
                logger.error(f"LangGraph failed: {err_msg}")
                
                # If the PDF is completely unreadable or encrypted, reject it immediately
                if "contains no readable text" in err_msg or "Encrypted" in err_msg or "Corrupted" in err_msg:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=err_msg
                    )
                
                # Otherwise, we do not raise an HTTP 500 here anymore, because we want to return 
                # the HumanReview failure safely via the response. 
                # If extraction completely blew up, the human_review node will catch it.
        finally:
            if os.path.exists(tmp_file_path):
                os.remove(tmp_file_path)
            
        # 3. Handle Extraction Fallbacks
        ext_data = final_state.get("complaint_fields")
        if not ext_data:
            # If extraction blew up, create a placeholder so DB persistence doesn't crash
            from app.schemas.ai_responses import ExtractionSchema
            ext_data = ExtractionSchema(
                complaint_type="UNKNOWN",
                description="Extraction failed. See PDF.",
                severity="UNKNOWN",
                batch_number="UNKNOWN",
                manufacturing_date="1970-01-01",
                expiry_date="1970-01-01"
            )
            
        from datetime import timedelta
        
        # Parse Dates safely
        mfg_date = datetime.now().date()
        exp_date = (datetime.now() + timedelta(days=365)).date()
        try:
            mfg_date = datetime.strptime(ext_data.manufacturing_date, "%m/%Y").date()
        except ValueError:
            pass
            
        try:
            parsed_exp = datetime.strptime(ext_data.expiry_date, "%m/%Y").date()
            if parsed_exp > mfg_date:
                exp_date = parsed_exp
        except ValueError:
            pass
            
        if exp_date <= mfg_date:
            exp_date = mfg_date + timedelta(days=365)
            
        cmp_date = None
        if getattr(ext_data, "complaint_date", None):
            try:
                # Trying ISO first then MM/YYYY
                if "-" in ext_data.complaint_date:
                    cmp_date = datetime.strptime(ext_data.complaint_date.strip(), "%Y-%m-%d").date()
                else:
                    cmp_date = datetime.strptime(ext_data.complaint_date.strip(), "%m/%Y").date()
            except ValueError:
                pass

        severity_mapping = {
            "LOW": Severity.LOW,
            "MEDIUM": Severity.MEDIUM,
            "HIGH": Severity.HIGH,
            "CRITICAL": Severity.CRITICAL
        }
        severity_val = severity_mapping.get(ext_data.severity.upper(), Severity.MEDIUM)
        
        final_complaint_type = complaint_type_override if complaint_type_override else ext_data.complaint_type

        # 4. Create Complaint Record via existing service
        complaint_in = ComplaintCreate(
            customer_name=ext_data.customer_name or "Unknown Customer",
            customer_email=getattr(ext_data, "customer_email", None),
            customer_phone=getattr(ext_data, "customer_phone", None),
            customer_organization=getattr(ext_data, "customer_organization", None),
            customer_address=getattr(ext_data, "customer_address", None),
            product_name=product_name,
            batch_number=ext_data.batch_number[:100],
            manufacturing_date=mfg_date,
            expiry_date=exp_date,
            complaint_date=cmp_date,
            complaint_type=final_complaint_type[:100],
            description=ext_data.description,
            severity=severity_val,
            source=ComplaintSource.PDF,
            uploaded_file_path=file_meta.storage_path
        )
        
        complaint = await complaint_service.create_complaint(db, complaint_in, current_user)
        
        # 5. Patch with AI generated fields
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
        
        # 6. Return rich API response
        return ComplaintAnalysisResponse(
            success=True,
            file=file_meta,
            complaint=ComplaintResponse.model_validate(complaint),
            extracted_fields=final_state.get("complaint_fields"),
            validation_result=final_state.get("validation_result"),
            risk_assessment=final_state.get("risk_response"),
            summary=final_state.get("summary_response"),
            root_cause=final_state.get("root_cause_response"),
            capa=final_state.get("capa_response"),
            human_review=final_state.get("human_review_response"),
            errors=final_state.get("errors", [])
        )

ai_pipeline_service = AIPipelineService()
