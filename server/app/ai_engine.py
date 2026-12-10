import json
import re
from typing import Any, Dict, List, Optional
from google import genai
from google.genai import types
from app.config import GEMINI_API_KEY, GEMINI_MODEL


def _get_client() -> Optional[genai.Client]:
    if not GEMINI_API_KEY or "your_gemini_api_key" in GEMINI_API_KEY:
        return None
    return genai.Client(api_key=GEMINI_API_KEY)


def _fallback_analysis(case_meta: Dict[str, Any]) -> Dict[str, Any]:
    category = case_meta.get("category", "WP(C)")
    case_no = case_meta.get("case_no", "")
    status = case_meta.get("status", "Pending")
    division = case_meta.get("concerned_division", "Concerned Division")
    next_hearing = case_meta.get("next_hearing_date", "Not Scheduled")
    petitioner = case_meta.get("petitioner", "Petitioner")
    referred = case_meta.get("referred_case", "")

    if category.upper() == "CONTC":
        return {
            "summary": (
                f"Contempt petition ({case_no}) filed by {petitioner} alleging non-compliance "
                f"with High Court directions{f' in {referred}' if referred else ''}. "
                f"Current stage: {status}."
            ),
            "chronology": [
                f"Referred Writ Petition: {referred}" if referred else "Original WP(C) order issued",
                f"Filing Date: {case_meta.get('filing_date', 'N/A')} — Contempt petition registered",
                f"Stage: {status} | Next Hearing: {next_hearing}",
            ],
            "court_directions": [
                "Submit Showcause / Compliance Affidavit before the next date of hearing.",
                "Ensure AG Office compliance communication (Letter No. 55658) is addressed promptly.",
            ],
            "deadline": next_hearing,
            "personal_appearance_risk": True,
            "pending_action": f"Coordinate with {division} to finalize Compliance/Showcause Affidavit and submit to AG Office.",
            "draft_requisition_letter": (
                f"To,\nThe {division},\nDepartment of Water Resources, Govt. of Odisha.\n\n"
                f"Subject: Urgent submission of Para-Wise Comments & Compliance Report in {case_no} ({petitioner}).\n\n"
                f"Sir/Madam,\nWith reference to the above contempt matter currently listed at stage '{status}' "
                f"(Next Hearing: {next_hearing}), you are requested to furnish the updated compliance status "
                f"and supporting documents immediately to avoid personal appearance / adverse orders.\n\n"
                f"Yours faithfully,\nLegal Cell, Department of Water Resources"
            ),
        }

    return {
        "summary": (
            f"Writ Petition ({case_no}) filed by {petitioner} regarding '{case_meta.get('subject', 'Service/Selection')}'. "
            f"Current stage: {status}."
        ),
        "chronology": [
            f"Filing Date: {case_meta.get('filing_date', 'N/A')} — Writ petition registered",
            f"Counter Affidavit filed and Rejoinder stage reached",
            f"Current Stage: {status} | Next Hearing: {next_hearing}",
        ],
        "court_directions": [
            "Review interim order and verify pleadings in Counter Affidavit vs. Rejoinder.",
            "Keep written instructions ready for Government Advocate for next listing.",
        ],
        "deadline": next_hearing,
        "personal_appearance_risk": False,
        "pending_action": f"Review Rejoinder filed by petitioner and obtain supplemental inputs from {division}.",
        "draft_requisition_letter": (
            f"To,\nThe {division},\nDepartment of Water Resources, Govt. of Odisha.\n\n"
            f"Subject: Supplemental Para-Wise Comments on Rejoinder in {case_no} ({petitioner}).\n\n"
            f"Sir/Madam,\nThe petitioner has filed a Rejoinder in {case_no} (Stage: {status}). "
            f"Please furnish factual verification and supporting records at the earliest for briefing the Government Advocate.\n\n"
            f"Yours faithfully,\nLegal Cell, Department of Water Resources"
        ),
    }


def generate_case_analysis(case_meta: Dict[str, Any], extracted_text: str) -> Dict[str, Any]:
    """Use Gemini to generate structured 1-page analysis JSON, with safe fallback."""
    client = _get_client()
    if client is None:
        return _fallback_analysis(case_meta)

    snippet = extracted_text[:28000]
    prompt = f"""You are an expert Legal AI Assistant for the Department of Water Resources (DoWR), Government of Odisha.
Analyze ONLY the following single case ({case_meta.get('case_no')}, Category: {case_meta.get('category')}).
Do not invent facts or mix any other case.

Case Metadata:
- Case No: {case_meta.get('case_no')}
- Category: {case_meta.get('category')}
- Petitioner: {case_meta.get('petitioner')}
- Judge: {case_meta.get('judge_name')}
- Status/Stage: {case_meta.get('status')}
- Next Hearing Date: {case_meta.get('next_hearing_date')}
- Concerned Division: {case_meta.get('concerned_division')}
- Office: {case_meta.get('office_name')}
- Referred Case: {case_meta.get('referred_case')}

Extracted Case Documents:
{snippet}

Return a valid JSON object with EXACTLY these keys:
- "summary": string (2-3 sentence executive summary grounded in the documents)
- "chronology": array of strings (key dated events)
- "court_directions": array of strings (specific court directions/compliance requirements)
- "deadline": string (next hearing or compliance deadline)
- "personal_appearance_risk": boolean (true if CONTC/contempt or personal appearance risk exists)
- "pending_action": string (clear next action for DoWR/division)
- "draft_requisition_letter": string (concise formal requisition letter to the concerned division)
"""
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        raw = (response.text or "").strip()
        raw = re.sub(r"^```json\s*|\s*```$", "", raw)
        parsed = json.loads(raw)
        fallback = _fallback_analysis(case_meta)
        for k, v in fallback.items():
            parsed.setdefault(k, v)
        return parsed
    except Exception:
        return _fallback_analysis(case_meta)


def _clean_answer_text(text: str) -> str:
    """Remove raw markdown symbols so chat answers render cleanly as plain text."""
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"^\s*\*\s+", "- ", text, flags=re.MULTILINE)
    return text.strip()


def _smart_fallback_answer(case_record: Dict[str, Any], question: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
    q = question.lower()
    case_no = case_record["case_no"]
    analysis = case_record.get("ai_analysis", {})
    division = case_record.get("concerned_division", "Not specified")
    office = case_record.get("office_name", "Department of Water Resources")
    next_hearing = case_record.get("next_hearing_date", "Not Scheduled")
    status = case_record.get("status", "Pending")

    if any(k in q for k in ("division", "office", "who", "submit", "responsible")):
        return (
            f"For {case_no}, the responsible division is {division} under {office}.\n\n"
            f"Pending Action: {analysis.get('pending_action', 'Submit updated inputs and para-wise comments.')}"
        )
    if any(k in q for k in ("hearing", "date", "deadline", "when", "order", "summarize")):
        directions = "\n".join(f"{i + 1}. {d}" for i, d in enumerate(analysis.get("court_directions", [])))
        return (
            f"Case {case_no} ({case_record.get('category')}) is currently at stage: {status}.\n"
            f"Next Hearing / Deadline: {next_hearing}\n\n"
            f"Summary: {analysis.get('summary', '')}\n\n"
            f"Key Directions:\n{directions}"
        )
    if any(k in q for k in ("instruction", "draft", "ag", "letter")):
        return (
            f"Draft Written Instructions / Requisition for {case_no}:\n\n"
            f"{analysis.get('draft_requisition_letter', '')}"
        )

    excerpt = retrieved_chunks[0]["text"][:500] if retrieved_chunks else analysis.get("summary", "")
    return (
        f"Case {case_no} ({case_record.get('category')}) — Stage: {status} | Next Hearing: {next_hearing}\n\n"
        f"Summary: {analysis.get('summary', '')}\n\n"
        f"Relevant Document Excerpt:\n{excerpt}"
    )


def answer_case_question(
    case_record: Dict[str, Any],
    question: str,
    retrieved_chunks: List[Dict[str, Any]],
    precedent_chunks: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Answer a user question strictly grounded in the selected case_no."""
    case_no = case_record["case_no"]
    citations = [
        {"doc_name": ch["doc_name"], "page": ch["page"]}
        for ch in retrieved_chunks
    ]

    context_blocks = "\n\n".join(
        f"[{ch['doc_name']} - Page {ch['page']}]\n{ch['text']}"
        for ch in retrieved_chunks
    )
    if not context_blocks:
        context_blocks = case_record.get("extracted_pdf_text", "")[:12000]

    precedent_text = ""
    if precedent_chunks:
        precedent_text = "\n\nRelated Other Cases (for precedent reference only):\n" + "\n\n".join(
            f"[{ch['case_no']} | {ch['doc_name']} - Page {ch['page']}]\n{ch['text']}"
            for ch in precedent_chunks
        )

    client = _get_client()
    if client is None:
        return {
            "case_no": case_no,
            "answer": _clean_answer_text(_smart_fallback_answer(case_record, question, retrieved_chunks)),
            "citations": citations,
            "model": f"{GEMINI_MODEL} (fallback)",
        }

    system_instruction = (
        f"You are the DoWR Odisha Legal AI Assistant. You are strictly scoped to Case No: {case_no} "
        f"(Category: {case_record.get('category')}). Answer the user's specific question directly and accurately "
        f"from this case's records. Never mix facts from other cases unless explicitly listed under "
        f"'Related Other Cases'. Write in clean plain text only: do NOT use markdown symbols such as **, ##, *, "
        f"or backticks. Use short paragraphs or numbered points, and cite sources inline like [DocName - Page X]."
    )

    user_prompt = f"""Case Metadata:
- Case No: {case_no}
- Category: {case_record.get('category')}
- Petitioner: {case_record.get('petitioner')}
- Judge: {case_record.get('judge_name')}
- Status: {case_record.get('status')}
- Next Hearing: {case_record.get('next_hearing_date')}
- Concerned Division: {case_record.get('concerned_division')}
- Referred Case: {case_record.get('referred_case')}

1-Page AI Analysis Summary:
{json.dumps(case_record.get('ai_analysis', {}), ensure_ascii=False, indent=2)}

Retrieved Document Excerpts for {case_no}:
{context_blocks}
{precedent_text}

User Question: {question}
"""
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
            ),
        )
        raw_answer = (response.text or "No response generated.").strip()
        return {
            "case_no": case_no,
            "answer": _clean_answer_text(raw_answer),
            "citations": citations,
            "model": GEMINI_MODEL,
        }
    except Exception:
        return {
            "case_no": case_no,
            "answer": _clean_answer_text(_smart_fallback_answer(case_record, question, retrieved_chunks)),
            "citations": citations,
            "model": f"{GEMINI_MODEL} (fallback)",
        }
