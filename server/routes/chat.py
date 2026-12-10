from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import get_case
from app.vector_store import query_case_chunks, query_other_cases
from app.ai_engine import answer_case_question

router = APIRouter(tags=["AI Chat"])


class ChatRequest(BaseModel):
    case_no: str
    question: str
    include_precedents: bool = False


@router.post("/chat")
def chat_with_case(payload: ChatRequest):
    record = get_case(payload.case_no)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{payload.case_no}' not found")

    # Strictly retrieve chunks for this specific case_no
    chunks = query_case_chunks(case_no=record["case_no"], query=payload.question, top_k=6)

    precedents = None
    if payload.include_precedents or "similar" in payload.question.lower() or "precedent" in payload.question.lower():
        precedents = query_other_cases(case_no=record["case_no"], query=payload.question, top_k=3)

    return answer_case_question(
        case_record=record,
        question=payload.question,
        retrieved_chunks=chunks,
        precedent_chunks=precedents,
    )
