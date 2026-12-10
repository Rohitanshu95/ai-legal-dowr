from fastapi import APIRouter
from app.database import get_sync_meta, list_cases

router = APIRouter(tags=["KPIs"])


@router.get("/kpis")
def get_kpis():
    cases = list_cases()
    sync_meta = get_sync_meta()

    total_cases = len(cases)
    contc_count = sum(1 for c in cases if c["category"].upper() == "CONTC")
    wpc_count = sum(1 for c in cases if "WP" in c["category"].upper())
    exp_count = sum(1 for c in cases if c["category"].upper() == "EXP")
    disposed_cases = sum(1 for c in cases if "disposed" in (c.get("status") or "").lower())
    pending_cases = total_cases - disposed_cases
    pending_pct = round((pending_cases / total_cases) * 100, 1) if total_cases else 0.0
    total_documents = sum(len(c.get("documents", [])) for c in cases)
    critical_alerts = sum(1 for c in cases if c["priority"] == "Critical")

    priority_queue = [
        {
            "case_no": c["case_no"],
            "category": c["category"],
            "petitioner": c["petitioner"],
            "concerned_division": c["concerned_division"],
            "status": c["status"],
            "next_hearing_date": c["next_hearing_date"],
            "days_left": c["days_left"],
            "priority": c["priority"],
            "document_count": len(c.get("documents", [])),
            "personal_appearance_risk": c.get("ai_analysis", {}).get("personal_appearance_risk", False),
            "pending_action": c.get("ai_analysis", {}).get("pending_action", ""),
        }
        for c in cases
    ]

    return {
        "summary": {
            "total_cases": total_cases,
            "pending_cases": pending_cases,
            "pending_pct": pending_pct,
            "disposed_cases": disposed_cases,
            "contc_count": contc_count,
            "wpc_count": wpc_count,
            "exp_count": exp_count,
            "total_documents": total_documents,
            "critical_alerts": critical_alerts,
        },
        "priority_queue": priority_queue,
        "sync_meta": sync_meta,
    }
