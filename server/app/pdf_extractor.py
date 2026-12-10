import re
from pathlib import Path
from typing import Any, Dict, List, Tuple
import fitz  # PyMuPDF


def extract_pdf_pages(pdf_path: Path, max_pages: int = 40) -> Tuple[List[Dict[str, Any]], int]:
    """Extract text page-by-page with 1-indexed page numbers."""
    pages: List[Dict[str, Any]] = []
    doc = fitz.open(str(pdf_path))
    total_pages = len(doc)
    try:
        for idx in range(min(total_pages, max_pages)):
            page = doc[idx]
            text = (page.get_text("text") or "").strip()
            if not text:
                text = f"[Scanned PDF page {idx + 1} - text not embedded; visual PDF review available in Split View]"
            pages.append({"page": idx + 1, "text": text})
    finally:
        doc.close()
    return pages, total_pages


def _extract_field(text: str, label: str) -> str:
    pattern = rf"{re.escape(label)}\s*:\s*(.+)"
    m = re.search(pattern, text, re.IGNORECASE)
    return m.group(1).strip() if m else ""


def parse_case_report(pdf_path: Path) -> Dict[str, Any]:
    """Parse structured metadata from an LMS Case_Report_*.pdf file."""
    pages, _ = extract_pdf_pages(pdf_path, max_pages=10)
    full_text = "\n".join(p["text"] for p in pages)

    category = _extract_field(full_text, "Case Category")
    reg_no = _extract_field(full_text, "Registration Number")
    stage = _extract_field(full_text, "Stage of Case")
    next_hearing = _extract_field(full_text, "Next Hearing Date")
    judge = _extract_field(full_text, "Judge Name(s)")
    subject = _extract_field(full_text, "Subject")
    filing_date = _extract_field(full_text, "Filing Date")

    # Extract Petitioner
    petitioner = ""
    pet_match = re.search(r"Petitioner and Advocate\s*\n\s*1\)\s*(.+)", full_text, re.IGNORECASE)
    if pet_match:
        petitioner = pet_match.group(1).strip()

    # Extract Respondents (field offices)
    respondents: List[str] = []
    resp_block = re.search(r"Respondent\s*\n(.*?)(?:Case Document Details|$)", full_text, re.DOTALL | re.IGNORECASE)
    if resp_block:
        for line in resp_block.group(1).splitlines():
            cleaned = re.sub(r"^\d+\)\s*", "", line).strip()
            if cleaned:
                respondents.append(cleaned)

    # Extract Referred Case
    referred_case = ""
    ref_match = re.search(r"REFERRED CASES.*?\n\s*1\s+(.+)", full_text, re.DOTALL | re.IGNORECASE)
    if ref_match:
        referred_case = ref_match.group(1).strip()

    # Determine primary office and concerned division from respondents
    office_name = "Department of Water Resources, Govt. of Odisha"
    concerned_division = "Water Resources Department, Bhubaneswar"
    for r in respondents:
        if "CHIEF ENGINEER" in r.upper():
            office_name = r.title()
            break
    for r in respondents:
        if any(k in r.upper() for k in ("EXECUTIVE ENGINEER", "SUPERINTENDING ENGINEER", "ASSISTANT ENGINEER")):
            concerned_division = r.title()
            break

    # Normalize case_no format: e.g., HCOC CONTC- 6582/2024 or HCOC WP(C)- 37328/2025
    case_no = f"HCOC {reg_no}" if reg_no else pdf_path.parent.name
    if reg_no and "/" in reg_no:
        prefix, rest = reg_no.split("/", 1)
        case_no = f"HCOC {prefix}- {rest}"

    return {
        "case_no": case_no,
        "category": category or ("CONTC" if "CONTC" in case_no.upper() else "WP(C)"),
        "registration_number": reg_no,
        "status": stage or "Pending",
        "next_hearing_date": next_hearing if next_hearing and next_hearing != "-" else "Not Scheduled",
        "judge_name": judge,
        "subject": subject,
        "filing_date": filing_date,
        "petitioner": petitioner,
        "respondents": respondents,
        "office_name": office_name,
        "concerned_division": concerned_division,
        "referred_case": referred_case,
        "raw_report_text": full_text,
    }
