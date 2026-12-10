from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.database import get_case, list_cases
from app.lms_adapter import sync_local_cases

router = APIRouter(tags=["Cases"])


@router.get("/cases")
def get_cases(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    division: Optional[str] = Query(default=None),
):
    rows = list_cases(search=search, category=category, priority=priority, division=division)
    return {
        "total": len(rows),
        "cases": [
            {
                "case_no": c["case_no"],
                "category": c["category"],
                "court_name": c["court_name"],
                "office_name": c["office_name"],
                "concerned_division": c["concerned_division"],
                "petitioner": c["petitioner"],
                "judge_name": c["judge_name"],
                "status": c["status"],
                "next_hearing_date": c["next_hearing_date"],
                "days_left": c["days_left"],
                "priority": c["priority"],
                "referred_case": c["referred_case"],
                "document_count": len(c.get("documents", [])),
                "personal_appearance_risk": c.get("ai_analysis", {}).get("personal_appearance_risk", False),
            }
            for c in rows
        ],
    }


@router.get("/cases/{case_no:path}/analysis")
def get_case_analysis(case_no: str):
    record = get_case(case_no)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{case_no}' not found")
    return {
        "case_no": record["case_no"],
        "category": record["category"],
        "court_name": record["court_name"],
        "office_name": record["office_name"],
        "concerned_division": record["concerned_division"],
        "petitioner": record["petitioner"],
        "judge_name": record["judge_name"],
        "status": record["status"],
        "next_hearing_date": record["next_hearing_date"],
        "days_left": record["days_left"],
        "priority": record["priority"],
        "referred_case": record["referred_case"],
        "pdf_path": record["pdf_path"],
        "documents": record["documents"],
        "ai_analysis": record["ai_analysis"],
        "updated_at": record["updated_at"],
    }


@router.post("/sync")
def trigger_sync(force_ai: bool = False):
    return sync_local_cases(force_ai=force_ai)
