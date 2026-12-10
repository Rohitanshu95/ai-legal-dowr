from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.database import get_case
from app.docx_generator import generate_docx

router = APIRouter(tags=["Drafts"])


class DraftRequest(BaseModel):
    case_no: str
    doc_type: str = "counter_affidavit"


@router.post("/draft-docx")
def create_draft_docx(payload: DraftRequest):
    record = get_case(payload.case_no)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{payload.case_no}' not found")

    out_path = generate_docx(record, doc_type=payload.doc_type)
    return FileResponse(
        path=str(out_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=out_path.name,
    )
