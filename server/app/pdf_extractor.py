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
                text = f"[Scanned PDF page {idx + 1} - text not embedded; visual PDF review available in Case Documents]"
            pages.append({"page": idx + 1, "text": text})
    finally:
        doc.close()
    return pages, total_pages


def _extract_field(text: str, label: str) -> str:
    pattern = rf"{re.escape(label)}\s*:\s*([^\n]+)"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return ""
    val = m.group(1).strip()
    # Stop if another label starts on the same line
    val = re.split(r"\s{2,}[A-Z][a-zA-Z\s]+:", val)[0].strip()
    return val


def _parse_hearings_from_text(full_text: str) -> List[Dict[str, str]]:
    """Extract hearing rows from History of Case Hearing section."""
    hearings: List[Dict[str, str]] = []
    block_match = re.search(
        r"History of Case Hearing\s*\n(.*?)(?:Orders\s*\n|Communication\s*\n|$)",
        full_text,
        re.DOTALL | re.IGNORECASE,
    )
    if not block_match:
        return hearings

    block = block_match.group(1)
    # Match dates like 30-10-2026 or 09-01-2026
    date_matches = list(re.finditer(r"(\d{2}-\d{2}-\d{4})", block))
    for i, dm in enumerate(date_matches):
        h_date = dm.group(1)
        start = max(0, dm.start() - 120)
        end = date_matches[i + 1].start() - 120 if i + 1 < len(date_matches) else len(block)
        chunk = " ".join(block[start:end].split())

        cause_list = "Special List" if "Special List" in chunk else ("Supplementary (Daily)" if "Supplementary" in chunk else "Daily List")
        judge_m = re.search(r"(Mr\.\s*Justice\s+[A-Za-z\s\.]+?)(?=\d{2}-\d{2}-\d{4})", chunk)
        judge = judge_m.group(1).strip() if judge_m else ""

        after_date = chunk[chunk.find(h_date) + len(h_date):].strip()
        # Try to split advocate and purpose
        purpose = ""
        advocate = ""
        for kw in ("Fresh Admission", "For Admission", "For Orders", "Final Disposal", "Admission"):
            if kw.lower() in after_date.lower():
                idx = after_date.lower().find(kw.lower())
                advocate = after_date[:idx].strip()
                purpose = after_date[idx:].strip()
                break
        if not purpose:
            purpose = after_date

        hearings.append({
            "date": h_date,
            "cause_list": cause_list,
            "judge": judge,
            "advocate": advocate or "State Counsel",
            "purpose": purpose or "Hearing",
            "bench": "Single Bench",
            "court_room": "-",
            "item_no": "-",
        })
    return hearings


def _parse_communications_from_text(full_text: str) -> List[Dict[str, str]]:
    """Extract AG / LMS communications from Communication table."""
    comms: List[Dict[str, str]] = []
    block_match = re.search(r"Communication\s*\n(.*?)(?:Page \d+ of \d+|$)", full_text, re.DOTALL | re.IGNORECASE)
    if not block_match:
        return comms

    block = block_match.group(1)
    date_matches = list(re.finditer(r"(\d{2}-\d{2}-\d{4})", block))
    for i, dm in enumerate(date_matches):
        c_date = dm.group(1)
        end = date_matches[i + 1].start() if i + 1 < len(date_matches) else len(block)
        chunk = " ".join(block[dm.end():end].split())
        letter_m = re.match(r"^(\d{4,6}|-)\s+", chunk)
        letter_no = letter_m.group(1) if letter_m else "-"

        subj = "Communication"
        for kw in ("Request to Submit Showcause Affidavit", "Request to Submit PWC", "Submit Counter Affidavit"):
            if kw.lower() in chunk.lower():
                subj = kw
                break

        comms.append({
            "date": c_date,
            "letter_no": letter_no,
            "subject": subj,
            "status": "Recorded in LMS",
        })
    return comms


def parse_case_report(pdf_path: Path) -> Dict[str, Any]:
    """Parse structured metadata from an LMS Case_Report_*.pdf file."""
    pages, _ = extract_pdf_pages(pdf_path, max_pages=10)
    full_text = "\n".join(p["text"] for p in pages)

    category = _extract_field(full_text, "Case Category")
    reg_no = _extract_field(full_text, "Registration Number")
    filing_no = _extract_field(full_text, "Filing Number")
    cnr_no = _extract_field(full_text, "CNR Number")
    filing_date = _extract_field(full_text, "Filing Date")
    reg_date = _extract_field(full_text, "Registration Date")
    stage = _extract_field(full_text, "Stage of Case")
    next_hearing = _extract_field(full_text, "Next Hearing Date")
    judge = _extract_field(full_text, "Judge Name(s)")
    subject = _extract_field(full_text, "Subject")
    case_type = _extract_field(full_text, "Case Type")

    petitioner = ""
    pet_advocate = ""
    pet_match = re.search(r"Petitioner and Advocate\s*\n\s*1\)\s*(.+?)(?:\n\s*Advocate\s*-\s*(.+))?(?:\n\s*Respondent|$)", full_text, re.DOTALL | re.IGNORECASE)
    if pet_match:
        petitioner = pet_match.group(1).strip().splitlines()[0].strip()
        if pet_match.group(2):
            pet_advocate = pet_match.group(2).strip().splitlines()[0].strip()

    respondents: List[str] = []
    resp_block = re.search(r"Respondent\s*\n(.*?)(?:Case Document Details|$)", full_text, re.DOTALL | re.IGNORECASE)
    if resp_block:
        for line in resp_block.group(1).splitlines():
            cleaned = re.sub(r"^\d+\)\s*", "", line).strip()
            if cleaned:
                respondents.append(cleaned)

    referred_case = ""
    ref_match = re.search(r"REFERRED CASES.*?\n\s*1\s+(.+)", full_text, re.DOTALL | re.IGNORECASE)
    if ref_match:
        referred_case = ref_match.group(1).strip()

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

    case_no = f"HCOC {reg_no}" if reg_no else pdf_path.parent.name
    if reg_no and "/" in reg_no:
        prefix, rest = reg_no.split("/", 1)
        case_no = f"HCOC {prefix}- {rest}"

    return {
        "case_no": case_no,
        "category": category or ("CONTC" if "CONTC" in case_no.upper() else "WP(C)"),
        "registration_number": reg_no,
        "filing_number": filing_no,
        "cnr_number": cnr_no,
        "case_type": case_type or "CIVIL",
        "registration_date": reg_date,
        "status": stage or "Pending",
        "next_hearing_date": next_hearing if next_hearing and next_hearing != "-" else "Not Scheduled",
        "judge_name": judge,
        "subject": subject,
        "filing_date": filing_date,
        "petitioner": petitioner,
        "petitioner_advocate": pet_advocate,
        "respondents": respondents,
        "office_name": office_name,
        "concerned_division": concerned_division,
        "referred_case": referred_case,
        "hearings": _parse_hearings_from_text(full_text),
        "communications": _parse_communications_from_text(full_text),
        "raw_report_text": full_text,
    }


def normalize_case_no_from_folder(folder_name: str) -> str:
    """Convert 'HCOC WP(C)- 206042026' -> 'HCOC WP(C)- 20604/2026'."""
    m = re.match(r"^(.*?)(\d+)(20\d{2})$", folder_name.strip())
    if m and "/" not in folder_name:
        prefix, num, year = m.groups()
        if len(num) >= 1:
            return f"{prefix}{num}/{year}"
    return folder_name


def parse_metadata_from_case_pdfs(folder_name: str, combined_text: str) -> Dict[str, Any]:
    """Fallback metadata parser when Case_Report_*.pdf is not present in a case folder."""
    case_no = normalize_case_no_from_folder(folder_name)
    category = "CONTC" if "CONTC" in case_no.upper() else ("EXP" if "EXP" in case_no.upper() else "WP(C)")

    cnr_m = re.search(r"CNR\s*No\.?\s*[:\-]?\s*([A-Z0-9]{10,20})", combined_text, re.IGNORECASE)
    cnr_no = cnr_m.group(1).strip() if cnr_m else ""

    pet_m = re.search(r"([A-Z][A-Za-z\s\.]{2,60}?)\s+[….…\.]+\s*Petitioner", combined_text)
    petitioner = re.sub(r"[\s\.…]+$", "", pet_m.group(1).splitlines()[0]).strip() if pet_m else ""

    adv_m = re.search(r"Petitioner\s*\n\s*([^\n]+?Adv(?:ocate)?\.?)", combined_text, re.IGNORECASE)
    pet_advocate = adv_m.group(1).strip() if adv_m else ""

    judge_m = re.search(r"CORAM:\s*\n\s*(?:THE HON['’]?BLE\s*(?:MR\.?\s*)?)?JUSTICE\s+([^\n]+)", combined_text, re.IGNORECASE)
    judge_name = f"Mr. Justice {judge_m.group(1).strip().title()}" if judge_m else ""

    # Extract order dates
    order_dates = re.findall(r"ORDER\s*\n\s*(\d{2}\.\d{2}\.\d{4})", combined_text, re.IGNORECASE)
    hearings: List[Dict[str, str]] = []
    seen_dates = set()
    for od in order_dates:
        norm_d = od.replace(".", "-")
        if norm_d in seen_dates:
            continue
        seen_dates.add(norm_d)
        hearings.append({
            "date": norm_d,
            "cause_list": "High Court Order",
            "judge": judge_name,
            "advocate": "State Counsel (ASC)",
            "purpose": "Order Passed",
            "bench": "Single Bench",
            "court_room": "-",
            "item_no": "-",
        })

    is_disposed = bool(re.search(r"Writ\s+Petition\s+is\s+disposed\s+of", combined_text, re.IGNORECASE))
    status = "Disposed" if is_disposed else "Pending"

    # Extract Memo / AG communications from filenames or text
    comms: List[Dict[str, str]] = []
    memo_m = re.search(r"Memo\s*No\.?\s*[-:\s]*(\d{4,6})\s*[-Dt\.\s]*(\d{2}[./]\d{2}[./]\d{4})", combined_text, re.IGNORECASE)
    if memo_m:
        comms.append({
            "date": memo_m.group(2).replace(".", "-").replace("/", "-"),
            "letter_no": memo_m.group(1),
            "subject": "AG Office Order Transmission Memo",
            "status": "Recorded",
        })

    office_name = "Department of Water Resources, Govt. of Odisha"
    concerned_division = "Additional Chief Secretary, Water Resources Department, Bhubaneswar"
    if "R&DM" in combined_text or "Revenue" in combined_text:
        concerned_division = "Water Resources Department & Revenue/Disaster Management Dept."

    return {
        "case_no": case_no,
        "category": category,
        "registration_number": case_no.replace("HCOC ", ""),
        "filing_number": "",
        "cnr_number": cnr_no,
        "case_type": "CIVIL",
        "registration_date": hearings[0]["date"] if hearings else "",
        "status": status,
        "next_hearing_date": "Disposed" if is_disposed else "Not Scheduled",
        "judge_name": judge_name,
        "subject": "Writ Petition (Extracted from Case PDFs)",
        "filing_date": hearings[0]["date"] if hearings else "",
        "petitioner": petitioner,
        "petitioner_advocate": pet_advocate,
        "respondents": ["State of Odisha & Others", "Department of Water Resources, Govt. of Odisha"],
        "office_name": office_name,
        "concerned_division": concerned_division,
        "referred_case": "",
        "hearings": hearings,
        "communications": comms,
        "raw_report_text": combined_text[:8000],
    }
