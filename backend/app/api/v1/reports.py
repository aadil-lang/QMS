import json
from collections import Counter
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.complaint import Complaint, ComplaintStatus, Severity
from app.models.user import User

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/dashboard")
async def get_dashboard_reports(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    product_id: str | None = Query(None),
    batch_number: str | None = Query(None),
    category: str | None = Query(None),
    risk_level: str | None = Query(None),
    status: str | None = Query(None)
):
    # Base query for filtering complaints
    filters = []
    if start_date:
        try:
            parsed_start = datetime.strptime(start_date, "%Y-%m-%d")
            filters.append(Complaint.created_at >= parsed_start)
        except ValueError:
            pass
    if end_date:
        try:
            parsed_end = datetime.strptime(end_date, "%Y-%m-%d")
            filters.append(Complaint.created_at <= parsed_end)
        except ValueError:
            pass
    if product_id:
        filters.append(Complaint.product_id == product_id)
    if batch_number:
        filters.append(Complaint.batch_number.ilike(f"%{batch_number}%"))
    if category:
        filters.append(Complaint.complaint_type == category)
    if risk_level:
        filters.append(Complaint.ai_risk == risk_level)
    if status:
        filters.append(Complaint.status == status)

    # Use selectinload to eagerly load the related product to avoid lazy loading issues in async context
    query = select(Complaint).options(selectinload(Complaint.product)).where(and_(*filters))
    result = await db.execute(query)
    complaints = result.scalars().all()

    # Metrics aggregation
    total_complaints = len(complaints)
    
    open_statuses = [ComplaintStatus.UPLOADED, ComplaintStatus.AI_ANALYZED, ComplaintStatus.UNDER_REVIEW, ComplaintStatus.INVESTIGATING]
    closed_statuses = [ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]
    
    open_complaints = sum(1 for c in complaints if c.status in open_statuses)
    closed_complaints = sum(1 for c in complaints if c.status in closed_statuses)
    critical_complaints = sum(1 for c in complaints if c.ai_risk == Severity.CRITICAL or c.severity == Severity.CRITICAL)
    
    # Needs human review metric
    needs_review = sum(1 for c in complaints if c.status == ComplaintStatus.UNDER_REVIEW or c.ai_risk == Severity.CRITICAL)

    # Resolution time (avg days to close)
    resolution_times = [
        (c.updated_at - c.created_at).total_seconds() / 86400
        for c in complaints if c.status in closed_statuses and c.updated_at
    ]
    avg_resolution_days = sum(resolution_times) / len(resolution_times) if resolution_times else 0

    # AI performance metrics
    confidences = [c.ai_confidence for c in complaints if c.ai_confidence is not None]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0

    # Trend (Report 1) - By Month for simplicity (YYYY-MM)
    trends = Counter(c.created_at.strftime("%Y-%m") for c in complaints if c.created_at)
    trend_data = [{"date": k, "count": v} for k, v in sorted(trends.items())]

    # Category Distribution (Report 2)
    categories = Counter(c.complaint_type for c in complaints if c.complaint_type)
    category_data = [{"name": k, "count": v} for k, v in categories.items()]

    # Product-wise (Report 3)
    product_stats = {}
    for c in complaints:
        pid = str(c.product_id)
        if pid not in product_stats:
            pname = c.product.name if c.product else "Unknown Product"
            product_stats[pid] = {"id": pid, "name": pname, "count": 0, "open": 0, "closed": 0, "critical": 0, "review": 0}
        
        product_stats[pid]["count"] += 1
        if c.status in open_statuses: product_stats[pid]["open"] += 1
        if c.status in closed_statuses: product_stats[pid]["closed"] += 1
        if c.ai_risk == Severity.CRITICAL: product_stats[pid]["critical"] += 1
        if c.status == ComplaintStatus.UNDER_REVIEW: product_stats[pid]["review"] += 1

    product_data = sorted(list(product_stats.values()), key=lambda x: x["count"], reverse=True)

    # Batch Analysis (Report 4)
    batch_stats = {}
    for c in complaints:
        bn = c.batch_number
        if not bn: continue
        if bn not in batch_stats:
            pname = c.product.name if c.product else "Unknown Product"
            batch_stats[bn] = {"batch": bn, "product": pname, "count": 0, "critical": 0}
        batch_stats[bn]["count"] += 1
        if c.ai_risk == Severity.CRITICAL: batch_stats[bn]["critical"] += 1

    batch_data = sorted(list(batch_stats.values()), key=lambda x: x["count"], reverse=True)[:50]

    # Risk Distribution (Report 5)
    risks = Counter(c.ai_risk.value if c.ai_risk else "UNASSIGNED" for c in complaints)
    risk_data = [{"name": k, "count": v} for k, v in risks.items()]

    # Root Cause Analysis (Report 7)
    root_causes = Counter()
    for c in complaints:
        if c.ai_root_cause:
            try:
                parsed = json.loads(c.ai_root_cause)
                if isinstance(parsed, dict) and "probable_root_causes" in parsed:
                    for rc in parsed["probable_root_causes"]:
                        root_causes[rc] += 1
                elif isinstance(parsed, list):
                    for rc in parsed:
                        root_causes[rc] += 1
            except Exception:
                pass
    rc_data = [{"name": k, "count": v} for k, v in root_causes.most_common(10)]

    # CAPA Insights (Report 8)
    capas = Counter()
    for c in complaints:
        if c.ai_capa:
            try:
                parsed = json.loads(c.ai_capa)
                if isinstance(parsed, dict):
                    if "corrective_actions" in parsed:
                        for ca in parsed["corrective_actions"]:
                            capas[ca] += 1
                    if "preventive_actions" in parsed:
                        for pa in parsed["preventive_actions"]:
                            capas[pa] += 1
                elif isinstance(parsed, list):
                    for ca in parsed:
                        capas[ca] += 1
            except Exception:
                pass
    capa_data = [{"name": k, "count": v} for k, v in capas.most_common(10)]

    # Status Distribution (Report 9)
    statuses = Counter(c.status.value for c in complaints)
    status_data = [{"name": k, "count": v} for k, v in statuses.items()]

    return {
        "kpis": {
            "total_complaints": total_complaints,
            "open_complaints": open_complaints,
            "closed_complaints": closed_complaints,
            "critical_complaints": critical_complaints,
            "needs_review": needs_review,
            "avg_resolution_days": round(avg_resolution_days, 1),
            "avg_ai_confidence": round(avg_confidence * 100, 1)
        },
        "trends": trend_data,
        "categories": category_data,
        "products": product_data,
        "batches": batch_data,
        "risks": risk_data,
        "root_causes": rc_data,
        "capa": capa_data,
        "statuses": status_data
    }
