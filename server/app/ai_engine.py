import json
import re
from typing import Any, Dict, List, Optional
from google import genai
from google.genai import types
from app.config import GEMINI_API_KEY, GEMINI_MODEL, LANGFUSE_ENABLED, LANGSMITH_TRACING_ENABLED, init_langfuse
from langfuse import get_client, observe, propagate_attributes
from langsmith import traceable, wrappers


def _get_client() -> Optional[genai.Client]:
    if not GEMINI_API_KEY or "your_gemini_api_key" in GEMINI_API_KEY:
        return None
    init_langfuse()
    client = genai.Client(api_key=GEMINI_API_KEY)
    if LANGSMITH_TRACING_ENABLED:
        return wrappers.wrap_gemini(
            client,
            tracing_extra={
                "tags": ["dowr-odisha", "gemini"],
                "metadata": {"model": GEMINI_MODEL},
            },
        )
    return client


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


def _build_structured_sections(case_meta: Dict[str, Any], base_analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Build deterministic structured tables for Case Information, Summary, Chronology, and History."""
    case_no = case_meta.get("case_no", "")
    category = case_meta.get("category", "WP(C)")
    reg_no = case_meta.get("registration_number", case_no)
    filing_no = case_meta.get("filing_number", "N/A")
    cnr_no = case_meta.get("cnr_number", "N/A")
    filing_date = case_meta.get("filing_date", "N/A")
    reg_date = case_meta.get("registration_date", "N/A")
    judge = case_meta.get("judge_name", "Hon'ble High Court Judge")
    stage = case_meta.get("status", "Pending")
    next_hearing = case_meta.get("next_hearing_date", "Not Scheduled")
    petitioner = case_meta.get("petitioner", "Petitioner")
    pet_adv = case_meta.get("petitioner_advocate", "Advocate on Record")
    respondents = case_meta.get("respondents", [])
    referred = case_meta.get("referred_case", "")
    hearings = case_meta.get("hearings", [])
    comms = case_meta.get("communications", [])
    docs_meta = case_meta.get("documents_meta", [])
    division = case_meta.get("concerned_division", "Concerned Division")

    # 1. Case Information tables
    case_info = {
        "registration_details": [
            {"field": "Court", "details": "High Court of Orissa, Cuttack"},
            {"field": "Case No.", "details": reg_no or case_no},
            {"field": "Diary / Filing No.", "details": filing_no or "N/A"},
            {"field": "CNR No.", "details": cnr_no or "N/A"},
            {"field": "Filing Date", "details": filing_date or "N/A"},
            {"field": "Registration Date", "details": reg_date or "N/A"},
            {"field": "Case Type", "details": case_meta.get("case_type", "CIVIL")},
            {"field": "Category", "details": f"{category} — {case_meta.get('subject', 'Litigation Matter')}"},
            {"field": "Bench", "details": f"Single Bench, {judge}" if judge else "High Court Bench"},
            {"field": "Stage", "details": stage},
            {"field": "Next Hearing", "details": next_hearing},
            {"field": "DoWR Branch", "details": "Legal Cell, Department of Water Resources"},
            {"field": "Government's Role", "details": "Opposite Parties / Respondents" if category != "CONTC" else "Opposite Parties (Alleged Contemnors)"},
        ],
        "linked_cases": [
            {"case": referred, "outcome": "Parent / Referred proceeding linked in LMS Case Report"}
        ] if referred else [],
        "petitioner": f"{petitioner} (Advocate: {pet_adv or 'On Record'})",
        "opposite_parties": respondents or [division, "Department of Water Resources, Govt. of Odisha"],
        "government_counsel": [
            {"name": h.get("advocate", "State Counsel"), "role": f"Appeared on {h.get('date', '')} ({h.get('cause_list', '')})"}
            for h in hearings
        ] or [{"name": "Office of the Advocate General", "role": "State Counsel"}],
        "hearings_so_far": [
            {
                "date": h.get("date", ""),
                "cause_list": h.get("cause_list", ""),
                "purpose": h.get("purpose", ""),
                "result": f"Listed before {h.get('judge', judge)}",
            }
            for h in hearings
        ],
        "documents_on_record": [
            {"document": d.get("name", ""), "date": f"{d.get('page_count', 1)} pages"}
            for d in docs_meta
        ],
        "ag_communications": comms,
        "pending_from_dowr": [
            base_analysis.get("pending_action", f"Coordinate with {division} for updated status."),
            "Ensure certified copies of latest court orders are uploaded to LMS.",
        ],
    }

    # 2. Case Summary (7-section template — uses AI-elaborated content when available)
    ai_brief_facts = base_analysis.get("brief_facts") or [
        base_analysis.get("summary", ""),
        f"Concerned field office / division mapped in LMS: {division}.",
    ]
    ai_court_orders = base_analysis.get("court_orders") or base_analysis.get("court_directions", [])
    ai_dept_action = base_analysis.get("department_action") or [
        f"Documents currently on record: {len(docs_meta)} case files ({', '.join(d.get('name', '') for d in docs_meta[:4])}).",
        f"AG Office communications recorded: {len(comms)}." if comms else "No pending AG communication recorded in Case Report.",
    ]
    ai_favour = base_analysis.get("examination_in_favour") or [
        "Departmental records and filed affidavits are indexed for verification.",
        "Para-wise factual position can be placed before Standing Counsel.",
    ]
    ai_concerns = base_analysis.get("examination_concerns") or [
        "Contempt / personal appearance risk if compliance or showcause affidavit is delayed."
        if category.upper() == "CONTC"
        else "Ensure rejoinder / representation averments are verified with field division before next action."
    ]
    ai_options = base_analysis.get("decision_options") or [
        {
            "option": "Option A – Defend / File Compliance & Showcause Affidavit",
            "description": f"Obtain verified inputs from {division} and file affidavit well before {next_hearing}.",
        },
        {
            "option": "Option B – Seek Further Instructions from Competent Authority",
            "description": "Escalate to Administrative Department / E-in-C for policy or financial concurrence if required.",
        },
    ]
    ai_steps = base_analysis.get("immediate_steps") or [
        base_analysis.get("pending_action", f"Obtain inputs from {division}."),
        "Coordinate with Appearing State Counsel / AG Office prior to next listing.",
        "Upload finalized affidavit / compliance copy to LMS 3.0.",
    ]

    case_summary = {
        "title": f"Case Summary – {case_no}",
        "subtitle": "Department of Water Resources, Government of Odisha – Legal Cell",
        "subject_line": base_analysis.get("subject_line") or f"{case_no} filed by {petitioner} — Current stage: {stage}. Case summary for decision.",
        "case_particulars": [
            {"particular": "Court", "details": "High Court of Orissa, Cuttack"},
            {"particular": "Case No. / CNR", "details": f"{reg_no or case_no} / {cnr_no or 'N/A'}"},
            {"particular": "Filing / Registration", "details": f"{filing_date or 'N/A'} / {reg_date or 'N/A'} (Diary No. {filing_no or 'N/A'})"},
            {"particular": "Nature", "details": f"{category} — {case_meta.get('subject', 'Departmental Litigation')}"},
            {"particular": "Bench", "details": judge or "Hon'ble High Court Bench"},
            {"particular": "Parent Case", "details": referred or "N/A"},
            {"particular": "Petitioner", "details": petitioner or "N/A"},
            {"particular": "Petitioner's Counsel", "details": pet_adv or "Advocate on Record"},
            {"particular": "Opp. Parties / Respondents", "details": "; ".join(respondents[:4]) if respondents else division},
            {"particular": "Present Stage", "details": stage},
            {"particular": "Next Date of Hearing", "details": next_hearing},
        ],
        "brief_facts": ai_brief_facts,
        "court_orders": ai_court_orders,
        "department_action": ai_dept_action,
        "present_status_notes": base_analysis.get("present_status_notes") or [
            f"Current stage in LMS: {stage}. Next hearing date: {next_hearing}.",
            f"AG Office communications recorded: {len(comms)}." if comms else "Monitor LMS for upcoming AG Office communications.",
        ],
        "present_status_hearings": [
            {
                "date": h.get("date", ""),
                "purpose": f"{h.get('purpose', '')} ({h.get('cause_list', '')})",
                "outcome": f"Heard by {h.get('judge', judge)}",
            }
            for h in hearings
        ],
        "examination_in_favour": ai_favour,
        "examination_concerns": ai_concerns,
        "decision_options": ai_options,
        "immediate_steps": ai_steps,
    }

    # 3. Case Chronology (Phase-wise Date | Event | Reference tables)
    chronology_rows = [
        {"date": filing_date or "On Record", "event": f"{case_no} filed by {petitioner}", "reference": f"Filing No. {filing_no or 'LMS Record'}"},
    ]
    if reg_date:
        chronology_rows.append({"date": reg_date, "event": f"Case registered as {reg_no}", "reference": "High Court / LMS Case Report"})
    for cm in comms:
        chronology_rows.append({"date": cm.get("date", ""), "event": cm.get("subject", "AG Communication"), "reference": f"Letter No. {cm.get('letter_no', '-')}"})
    for h in hearings:
        chronology_rows.append({"date": h.get("date", ""), "event": f"Listed: {h.get('purpose', '')} before {h.get('judge', judge)}", "reference": h.get("cause_list", "Cause List")})
    if next_hearing and next_hearing != "Not Scheduled":
        chronology_rows.append({"date": next_hearing, "event": f"Next scheduled hearing — Stage: {stage}", "reference": "High Court Cause List"})

    case_chronology = {
        "title": f"Case Chronology – {case_no}",
        "subtitle": "Department of Water Resources, Government of Odisha – Legal Cell",
        "intro": f"Chronological progression of {case_no} ({category}) — current stage: {stage}, next hearing: {next_hearing}.",
        "phases": base_analysis.get("chronology_phases") or [
            {
                "heading": "A. Primary / Referred Proceeding",
                "rows": [
                    {"date": "Parent Matter", "event": f"Linked / Referred proceeding: {referred}", "reference": "LMS Case Report"}
                ] if referred else [
                    {"date": filing_date or "Initial", "event": f"Cause of action / Writ petition initiated by {petitioner}", "reference": "Petition Record"}
                ],
            },
            {
                "heading": f"B. Proceedings in {case_no}",
                "rows": chronology_rows,
            },
        ],
        "related_cases": base_analysis.get("related_cases") or [],
        "note": "Dates and hearing particulars are extracted from LMS Case Report and indexed case PDFs.",
    }

    # 4. Case History (LMS 3.0 Timeline + 4-part Court Proceedings tables)
    proceedings_rows = []
    for idx, h in enumerate(hearings, start=1):
        next_d = hearings[idx]["date"] if idx < len(hearings) else next_hearing
        proceedings_rows.append({
            "sl_no": idx,
            "date": h.get("date", ""),
            "bench": f"{h.get('bench', 'Single Bench')}, {h.get('judge', judge)}",
            "cause_list_details": f"{h.get('cause_list', '')}, Item No. {h.get('item_no', '-')}",
            "purpose": h.get("purpose", ""),
            "advocate": h.get("advocate", "State Counsel"),
            "outcome": "Matter heard / adjourned",
            "next_date": next_d or "-",
        })
    if next_hearing and next_hearing != "Not Scheduled":
        proceedings_rows.append({
            "sl_no": len(proceedings_rows) + 1,
            "date": next_hearing,
            "bench": "To be updated",
            "cause_list_details": "To be updated",
            "purpose": stage,
            "advocate": "To be updated",
            "outcome": "Awaiting proceedings",
            "next_date": "-",
        })

    case_history = {
        "particulars": [
            {"particular": "Case Number", "details": case_no},
            {"particular": "Diary Filing No.", "details": filing_no or "N/A"},
            {"particular": "Department", "details": "Water Resources Department"},
            {"particular": "Case Category", "details": "Contempt Case" if category.upper() == "CONTC" else f"{category} Matter"},
            {"particular": "Present Status", "details": stage},
            {"particular": "Next Date of Hearing", "details": next_hearing},
        ],
        "timeline": [
            *(
                [{
                    "date": next_hearing,
                    "purpose": f"Hearing: {stage}",
                    "order_status": "No Order",
                    "cause_list_type": "UPCOMING",
                    "judge": judge or "To be notified",
                    "advocate": "To be updated",
                    "stage": stage,
                    "adjourned_date": "-",
                    "is_upcoming": True,
                }] if next_hearing and next_hearing != "Not Scheduled" else []
            ),
            *[
                {
                    "date": h.get("date", ""),
                    "purpose": f"Hearing: {h.get('purpose', '')}",
                    "order_status": "No Order",
                    "cause_list_type": h.get("cause_list", "Daily List"),
                    "judge": h.get("judge", judge),
                    "advocate": h.get("advocate", "State Counsel"),
                    "stage": h.get("purpose", ""),
                    "adjourned_date": hearings[i + 1]["date"] if i + 1 < len(hearings) else next_hearing,
                    "is_upcoming": False,
                    "bench": h.get("bench", "Single Bench"),
                    "court_room": h.get("court_room", "-"),
                    "item_no": h.get("item_no", "-"),
                }
                for i, h in reversed(list(enumerate(hearings)))
            ],
        ],
        "proceedings_table": proceedings_rows,
        "present_position": [
            f"The matter was last listed on {hearings[-1]['date']} before the Hon'ble Court." if hearings else "Case registered in LMS.",
            f"The next date of hearing is: {next_hearing}.",
            f"Current stage in LMS: {stage}.",
            "Further proceedings and compliance are to be updated after the next hearing.",
        ],
        "department_actions": [
            {"sl_no": 1, "action_point": base_analysis.get("pending_action", "Prepare and submit required affidavit / inputs"), "status": "Requested" if category.upper() == "CONTC" else "In Progress"},
            {"sl_no": 2, "action_point": "Coordination with the appearing Government Advocate", "status": "To be updated"},
            {"sl_no": 3, "action_point": "Monitoring of the next hearing date", "status": "Pending"},
        ],
    }

    return {
        "case_info": case_info,
        "case_summary": case_summary,
        "case_chronology": case_chronology,
        "case_history": case_history,
    }


@observe(name="generate-case-analysis", as_type="chain", capture_input=False, capture_output=False)
@traceable(name="generate_case_analysis", run_type="chain")
def generate_case_analysis(case_meta: Dict[str, Any], extracted_text: str) -> Dict[str, Any]:
    """Use Gemini to generate structured 1-page analysis + 5-part tabular sections, with safe fallback."""
    case_no = case_meta.get("case_no", "")
    category = case_meta.get("category", "")
    with propagate_attributes(
        tags=["dowr-odisha", "case-analysis"],
        metadata={"case_no": case_no, "category": category, "feature": "case-analysis"},
    ):
        if LANGFUSE_ENABLED:
            get_client().update_current_span(
                input={"case_no": case_no, "category": category, "text_length": len(extracted_text)}
            )
        result = _run_case_analysis(case_meta, extracted_text)
        if LANGFUSE_ENABLED:
            get_client().update_current_span(
                output={"summary": result.get("summary", ""), "priority": result.get("priority", "")}
            )
        return result


def _run_case_analysis(case_meta: Dict[str, Any], extracted_text: str) -> Dict[str, Any]:
    fallback = _fallback_analysis(case_meta)
    client = _get_client()
    if client is None:
        fallback.update(_build_structured_sections(case_meta, fallback))
        return fallback

    snippet = extracted_text[:48000]
    prompt = f"""You are a Senior Legal Officer in the Department of Water Resources (DoWR), Government of Odisha – Legal Cell.
Prepare a thorough, decision-ready Case Summary and Case Chronology ONLY for {case_meta.get('case_no')} (Category: {case_meta.get('category')}), matching the exact depth and style of a formal DoWR Legal Cell note.
Include exact dates, letter/memo numbers, office orders, party names, case numbers, rules/resolutions, and financial or contempt implications found in the documents. Do not invent facts or mix any other case.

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
- "subject_line": string (formal Sub: line naming petitioner, main opposite party, parent case if any, and "Case summary for decision.")
- "brief_facts": array of 4 to 6 detailed factual paragraphs (background, service/recruitment/land details, petitioner's claim, and relied-upon precedents from the PDFs)
- "court_orders": array of 3 to 5 detailed paragraphs (specific High Court orders, dates, directions, compliance timelines, and service dates)
- "department_action": array of 3 to 5 detailed paragraphs (speaking orders, counter/compliance affidavits filed, rejoinder, AG memos, and specific legal/factual grounds taken by DoWR)
- "present_status_notes": array of 2 to 4 paragraphs (filing details, AG Office reminders/deadlines, pending affidavits, and missing order copies)
- "examination_in_favour": array of 3 to 4 detailed legal/factual points favouring the Department
- "examination_concerns": array of 3 to 6 detailed risk points, weak grounds, compliance gaps, or financial/contempt exposure
- "decision_options": array of 2 objects with keys "option" and "description" (Option A – Defend / Contest, Option B – Comply / Alternative, each ending with explicit "Risk: ...")
- "immediate_steps": array of 4 to 5 concrete numbered action steps for DoWR
- "chronology": array of strings (key dated events)
- "chronology_phases": array of 2 to 3 objects, each with "heading" (e.g. "A. Background & Service/Factual History", "B. Parent Writ / Earlier Proceedings", "C. Current Proceeding") and "rows" (array of {{"date": "...", "event": "...", "reference": "..."}})
- "court_directions": array of strings (specific court directions/compliance requirements)
- "deadline": string (next hearing or compliance deadline)
- "personal_appearance_risk": boolean (true if CONTC/contempt or personal appearance risk exists)
- "priority": string (exactly one of "Critical", "High", "Medium", "Low" — use "Critical" for CONTC/contempt/showcause/personal appearance risk/hearing within 7 days/urgent AG compliance notice; "High" for EXP/Admission/pending counter affidavit; "Medium" for routine active WP(C)/Rejoinder; "Low" for Disposed cases)
- "priority_reason": string (1 short sentence explaining why this priority was assigned)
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
        for k, v in fallback.items():
            parsed.setdefault(k, v)
        parsed.update(_build_structured_sections(case_meta, parsed))
        return parsed
    except Exception:
        fallback.update(_build_structured_sections(case_meta, fallback))
        return fallback


DRAFT_TYPE_LABELS: Dict[str, str] = {
    "counter_affidavit": "Counter Affidavit",
    "showcause_affidavit": "Showcause Affidavit",
    "compliance_affidavit": "Compliance Affidavit",
    "written_instructions": "Written Instructions to Government Advocate",
    "time_petition": "Time Petition",
    "para_wise_reply": "Para-Wise Comments / Reply",
    "requisition_letter": "Information Requisition Letter",
}


def detect_draft_intent(
    question: str,
    mode: str = "auto",
    draft_type: Optional[str] = None,
) -> tuple[bool, Optional[str]]:
    """Determine whether the chat turn is a drafting request and infer the document type."""
    q = question.lower()
    normalized_type = draft_type if draft_type in DRAFT_TYPE_LABELS else None

    if mode == "qa":
        return False, None

    draft_keywords = (
        "draft", "prepare", "write", "compose", "affidavit", "time petition",
        "para-wise", "parawise", "written instruction", "requisition",
        "showcause", "show cause", "compliance report", "prayer",
        "reply to petition", "refine", "rewrite", "make paragraph", "make para",
    )
    is_draft = mode == "draft" or any(k in q for k in draft_keywords)
    if not is_draft:
        return False, None

    if normalized_type:
        return True, normalized_type

    if "time petition" in q or "extension of time" in q or "weeks time" in q:
        return True, "time_petition"
    if "compliance" in q:
        return True, "compliance_affidavit"
    if "showcause" in q or "show cause" in q:
        return True, "showcause_affidavit"
    if "written instruction" in q or "ag" in q or "advocate general" in q:
        return True, "written_instructions"
    if "requisition" in q:
        return True, "requisition_letter"
    if "para-wise" in q or "parawise" in q or "para wise" in q:
        return True, "para_wise_reply"
    return True, "counter_affidavit"


def _clean_answer_text(text: str) -> str:
    """Remove raw markdown symbols so chat answers render cleanly as plain text."""
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"^\s*\*\s+", "- ", text, flags=re.MULTILINE)
    return text.strip()


def _fallback_court_draft(
    case_record: Dict[str, Any],
    doc_type: str,
    question: str,
    retrieved_chunks: List[Dict[str, Any]],
) -> str:
    case_no = case_record["case_no"]
    category = case_record.get("category", "WP(C)")
    petitioner = case_record.get("petitioner", "Petitioner")
    division = case_record.get("concerned_division", "Concerned Division")
    office = case_record.get("office_name", "Department of Water Resources")
    status = case_record.get("status", "Pending")
    next_hearing = case_record.get("next_hearing_date", "Not Scheduled")
    referred = case_record.get("referred_case", "")
    analysis = case_record.get("ai_analysis", {})
    doc_label = DRAFT_TYPE_LABELS.get(doc_type, "Court Submission")

    if doc_type in ("written_instructions", "requisition_letter"):
        return (
            f"GOVERNMENT OF ODISHA\n"
            f"DEPARTMENT OF WATER RESOURCES ({office})\n\n"
            f"Subject: {doc_label} in {case_no} ({petitioner} vs. State of Odisha & Others)\n\n"
            f"Sir/Madam,\n\n"
            f"With utmost respect, I am directed to furnish the following factual instructions in respect of "
            f"{case_no} ({category}), presently at stage '{status}' (Next Hearing: {next_hearing}), "
            f"for kind perusal and necessary submission before the Hon'ble High Court of Orissa:\n\n"
            f"1. Brief Background: {analysis.get('summary', 'Matter pertains to departmental action under review.')}\n\n"
            f"2. Concerned Division & Pending Action: {division} has been instructed to ensure: "
            f"{analysis.get('pending_action', 'Submission of verified records and para-wise comments.')}\n\n"
            f"3. Key Court Directions:\n"
            + "\n".join(f"   - {d}" for d in analysis.get("court_directions", ["Comply with Hon'ble Court orders."]))
            + "\n\nIt is respectfully requested that the above position may kindly be placed before the Hon'ble Court.\n\n"
            f"Yours faithfully,\n"
            f"Authorized Officer, {division}\n"
            f"Department of Water Resources, Govt. of Odisha"
        )

    chronology_lines = "\n".join(
        f"   ({chr(97 + i)}) {item}" for i, item in enumerate(analysis.get("chronology", [])[:4])
    )
    excerpt_line = (
        retrieved_chunks[0]["text"][:350].replace("\n", " ")
        if retrieved_chunks
        else analysis.get("summary", "")
    )
    prayer_text = (
        "grant four (4) weeks' further time to the Opposite Parties/Contemnors to file the detailed compliance/counter affidavit"
        if doc_type == "time_petition"
        else "accept this humble submission on record, dispense with any personal appearance, and pass such other order(s) as Your Lordships may deem fit and proper"
    )

    return (
        f"IN THE HIGH COURT OF ORISSA AT CUTTACK\n"
        f"{case_no} ({category})\n\n"
        f"IN THE MATTER OF:\n"
        f"{petitioner} ... Petitioner\n"
        f"- VERSUS -\n"
        f"State of Odisha & Others (Department of Water Resources) ... Opposite Parties\n\n"
        f"{doc_label.upper()} ON BEHALF OF THE OPPOSITE PARTIES\n\n"
        f"MOST RESPECTFULLY SHOWETH:\n\n"
        f"1. That the deponent, representing {division}, {office}, is duly authorized and competent to swear this "
        f"{doc_label} on behalf of the Opposite Parties based on official records.\n\n"
        f"2. That the deponent begs to submit with utmost respect and humility that the Opposite Parties hold the "
        f"orders of this Hon'ble Court in the highest esteem and have no intention whatsoever to disobey any direction"
        f"{f' passed in {referred}' if referred else ''}.\n\n"
        f"3. That the brief factual position emerging from the case records is humbly submitted as under:\n"
        f"{chronology_lines or '   (a) The matter is currently under active departmental examination.'}\n\n"
        f"4. That as per the case record ({excerpt_line}), necessary steps are being expedited: "
        f"{analysis.get('pending_action', 'Verification of records is underway.')}\n\n"
        f"PRAYER\n"
        f"In the premises aforesaid, it is most humbly prayed that Your Lordships may graciously be pleased to "
        f"{prayer_text}, in the interest of justice.\n\n"
        f"And for this act of kindness, the Opposite Parties shall, as in duty bound, ever pray.\n\n"
        f"VERIFICATION\n"
        f"I, the deponent above named, do hereby verify that the facts stated above are true to the best of my "
        f"knowledge and based on official records.\n\n"
        f"DEPONENT\n"
        f"({division}, DoWR, Govt. of Odisha)\n"
        f"[Note: Preliminary AI draft — verify all dates and annexures before filing.]"
    )


def _build_court_draft_instruction(case_record: Dict[str, Any], doc_type: str) -> str:
    case_no = case_record["case_no"]
    category = case_record.get("category", "WP(C)")
    doc_label = DRAFT_TYPE_LABELS.get(doc_type, "Court Submission")

    if doc_type in ("written_instructions", "requisition_letter"):
        structure = (
            "Structure it as an official Government of Odisha / DoWR formal communication with: "
            "1) Header & Subject with Case No. and Parties, "
            "2) Respectful opening, "
            "3) Numbered factual points & para-wise inputs citing exact dates, memo/letter numbers, and [DocName - Page X], "
            "4) Respectful closing and official sign-off block."
        )
    else:
        structure = (
            "Structure it strictly in Orissa High Court pleading format: "
            "1) Cause Title: 'IN THE HIGH COURT OF ORISSA AT CUTTACK', Case No., Petitioner vs. State of Odisha & Others, "
            f"2) Document Heading: '{doc_label.upper()} ON BEHALF OF THE OPPOSITE PARTIES', "
            "3) 'MOST RESPECTFULLY SHOWETH:', "
            "4) Numbered paragraphs (1., 2., 3., ...) written in humble, deferential third-person legal prose "
            "('That the deponent begs to submit with utmost respect...', 'That in humble compliance with...'), "
            "analyzing the case documents and citing exact dates, annexures, order numbers, and [DocName - Page X], "
            "5) Formal 'PRAYER' ('In the premises aforesaid, it is most humbly prayed that Your Lordships may graciously be pleased to...'), "
            "6) 'VERIFICATION' and 'DEPONENT' placeholder block."
        )

    return (
        f"You are a senior Government Legal Draftsman for the Department of Water Resources (DoWR), Govt. of Odisha. "
        f"You are strictly scoped to Case No: {case_no} (Category: {category}). "
        f"The user wants to draft a {doc_label}. Analyze all provided case metadata, chronology, court directions, and "
        f"document excerpts carefully, and produce a complete, humble, court-ready draft. "
        f"{structure} "
        f"Never invent facts, dates, or letter numbers not present in the provided records—if a specific detail is missing, "
        f"use a clear bracketed placeholder like [Insert Memo No./Date]. "
        f"Write in clean plain text only: do NOT use markdown symbols such as **, ##, *, or backticks."
    )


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


@observe(name="answer-case-question", as_type="chain", capture_input=False, capture_output=False)
@traceable(name="answer_case_question", run_type="chain")
def answer_case_question(
    case_record: Dict[str, Any],
    question: str,
    retrieved_chunks: List[Dict[str, Any]],
    precedent_chunks: Optional[List[Dict[str, Any]]] = None,
    mode: str = "auto",
    draft_type: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Answer a user question or draft a humble court-ready document scoped to the selected case_no."""
    case_no = case_record["case_no"]
    is_draft, suggested_doc_type = detect_draft_intent(question, mode=mode, draft_type=draft_type)
    if LANGFUSE_ENABLED:
        get_client().update_current_span(
            input={
                "case_no": case_no,
                "question": question,
                "num_chunks": len(retrieved_chunks),
                "mode": mode,
            },
            metadata={
                "is_draft": is_draft,
                "suggested_doc_type": suggested_doc_type or "",
            },
        )
    result = _run_answer_case_question(
        case_record=case_record,
        question=question,
        retrieved_chunks=retrieved_chunks,
        precedent_chunks=precedent_chunks,
        mode=mode,
        draft_type=draft_type,
        history=history,
        is_draft=is_draft,
        suggested_doc_type=suggested_doc_type,
    )
    if LANGFUSE_ENABLED:
        get_client().update_current_span(
            output={"answer": result.get("answer", ""), "model": result.get("model", "")}
        )
    return result


def _run_answer_case_question(
    case_record: Dict[str, Any],
    question: str,
    retrieved_chunks: List[Dict[str, Any]],
    precedent_chunks: Optional[List[Dict[str, Any]]] = None,
    mode: str = "auto",
    draft_type: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
    is_draft: bool = False,
    suggested_doc_type: Optional[str] = None,
) -> Dict[str, Any]:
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
        context_blocks = case_record.get("extracted_pdf_text", "")[:14000]

    precedent_text = ""
    if precedent_chunks:
        precedent_text = "\n\nRelated Other Cases (for precedent reference only):\n" + "\n\n".join(
            f"[{ch['case_no']} | {ch['doc_name']} - Page {ch['page']}]\n{ch['text']}"
            for ch in precedent_chunks
        )

    history_text = ""
    if history:
        recent = history[-6:]
        formatted_turns = "\n".join(
            f"{'User' if h.get('role') == 'user' else 'Assistant'}: {h.get('text', '')[:1500]}"
            for h in recent
            if h.get("text")
        )
        if formatted_turns:
            history_text = f"\n\nRecent Conversation History (for context/refinement):\n{formatted_turns}\n"

    def _fallback_response() -> Dict[str, Any]:
        if is_draft and suggested_doc_type:
            raw = _fallback_court_draft(case_record, suggested_doc_type, question, retrieved_chunks)
        else:
            raw = _smart_fallback_answer(case_record, question, retrieved_chunks)
        return {
            "case_no": case_no,
            "answer": _clean_answer_text(raw),
            "citations": citations,
            "model": f"{GEMINI_MODEL} (fallback)",
            "is_draft": is_draft,
            "suggested_doc_type": suggested_doc_type,
        }

    client = _get_client()
    if client is None:
        return _fallback_response()

    if is_draft and suggested_doc_type:
        system_instruction = _build_court_draft_instruction(case_record, suggested_doc_type)
    else:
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
{precedent_text}{history_text}
User Request: {question}
"""
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.25 if is_draft else 0.2,
            ),
        )
        raw_answer = (response.text or "No response generated.").strip()
        return {
            "case_no": case_no,
            "answer": _clean_answer_text(raw_answer),
            "citations": citations,
            "model": GEMINI_MODEL,
            "is_draft": is_draft,
            "suggested_doc_type": suggested_doc_type,
        }
    except Exception:
        return _fallback_response()
