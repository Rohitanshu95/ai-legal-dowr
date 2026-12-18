from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.database import get_case
from app.docx_generator import generate_docx

router = APIRouter(tags=["Drafts"])


class DraftRequest(BaseModel):
    case_no: str
    doc_type: str = "counter_affidavit"
    custom_content: Optional[str] = None
    custom_title: Optional[str] = None


@router.post("/draft-docx")
def create_draft_docx(payload: DraftRequest):
    record = get_case(payload.case_no)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{payload.case_no}' not found")

    out_path = generate_docx(
        record,
        doc_type=payload.doc_type,
        custom_content=payload.custom_content,
        custom_title=payload.custom_title,
    )
    return FileResponse(
        path=str(out_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=out_path.name,
    )
