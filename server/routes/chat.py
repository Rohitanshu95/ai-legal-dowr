from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.config import LANGFUSE_ENABLED
from app.database import get_case
from app.vector_store import query_case_chunks, query_other_cases
from app.ai_engine import answer_case_question, detect_draft_intent
from langfuse import get_client, observe, propagate_attributes
from langsmith import traceable

router = APIRouter(tags=["AI Chat"])


class HistoryMessage(BaseModel):
    role: str
    text: str


class ChatRequest(BaseModel):
    case_no: str
    question: str
    include_precedents: bool = False
    mode: str = "auto"
    draft_type: Optional[str] = None
    history: List[HistoryMessage] = []


@router.post("/chat")
@observe(name="chat-response", capture_input=False, capture_output=False)
@traceable(name="chat_with_case", run_type="chain")
def chat_with_case(payload: ChatRequest):
    record = get_case(payload.case_no)
    if not record:
        raise HTTPException(status_code=404, detail=f"Case '{payload.case_no}' not found")

    with propagate_attributes(
        session_id=f"case-{record['case_no']}",
        tags=["dowr-odisha", payload.mode],
        metadata={
            "case_no": record["case_no"],
            "category": record.get("category", ""),
            "feature": "case-chat",
            "include_precedents": str(payload.include_precedents),
        },
    ):
        if LANGFUSE_ENABLED:
            get_client().update_current_span(
                input={
                    "question": payload.question,
                    "case_no": record["case_no"],
                    "mode": payload.mode,
                }
            )

        is_draft, _ = detect_draft_intent(payload.question, mode=payload.mode, draft_type=payload.draft_type)
        top_k = 14 if is_draft else 6

        # Strictly retrieve chunks for this specific case_no
        chunks = query_case_chunks(case_no=record["case_no"], query=payload.question, top_k=top_k)

        precedents = None
        if payload.include_precedents or "similar" in payload.question.lower() or "precedent" in payload.question.lower():
            precedents = query_other_cases(case_no=record["case_no"], query=payload.question, top_k=3)

        result = answer_case_question(
            case_record=record,
            question=payload.question,
            retrieved_chunks=chunks,
            precedent_chunks=precedents,
            mode=payload.mode,
            draft_type=payload.draft_type,
            history=[h.model_dump() for h in payload.history],
        )

        if LANGFUSE_ENABLED:
            get_client().update_current_span(
                output={
                    "answer": result.get("answer", ""),
                    "is_draft": result.get("is_draft"),
                    "suggested_doc_type": result.get("suggested_doc_type"),
                }
            )
        return result
