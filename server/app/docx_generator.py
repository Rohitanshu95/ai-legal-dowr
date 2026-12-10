import re
from pathlib import Path
from typing import Any, Dict
from docx import Document
from docx.shared import Pt
from app.config import EXPORTS_DIR


DOC_TITLES = {
    "requisition_letter": "INFORMATION REQUISITION LETTER TO CONCERNED DIVISION",
    "counter_affidavit": "PRELIMINARY COUNTER / SHOWCAUSE AFFIDAVIT (DRAFT)",
    "compliance_affidavit": "COMPLIANCE AFFIDAVIT (DRAFT)",
    "written_instructions": "WRITTEN INSTRUCTIONS TO GOVERNMENT ADVOCATE",
}


def generate_docx(case_record: Dict[str, Any], doc_type: str = "counter_affidavit") -> Path:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    case_no = case_record["case_no"]
    analysis = case_record.get("ai_analysis", {})
    title = DOC_TITLES.get(doc_type, "LEGAL DRAFT DOCUMENT")

    heading = doc.add_heading("GOVERNMENT OF ODISHA", level=1)
    heading.alignment = 1
    sub = doc.add_heading("DEPARTMENT OF WATER RESOURCES (DoWR)", level=2)
    sub.alignment = 1

    doc.add_paragraph(f"Document Type: {title}")
    doc.add_paragraph(f"Case Number: {case_no} ({case_record.get('category', '')})")
    doc.add_paragraph(f"Court: {case_record.get('court_name', 'HIGH COURT, ORISSA, CUTTACK')}")
    doc.add_paragraph(f"Petitioner: {case_record.get('petitioner', 'N/A')}")
    doc.add_paragraph(f"Concerned Division: {case_record.get('concerned_division', 'N/A')}")
    doc.add_paragraph(f"Current Stage: {case_record.get('status', 'N/A')} | Next Hearing: {case_record.get('next_hearing_date', 'N/A')}")
    doc.add_paragraph("")

    if doc_type == "requisition_letter":
        doc.add_heading("Draft Requisition Letter", level=2)
        doc.add_paragraph(analysis.get("draft_requisition_letter", "Requisition letter content."))
    else:
        doc.add_heading("1. Case Summary", level=2)
        doc.add_paragraph(analysis.get("summary", ""))

        doc.add_heading("2. Chronology of Events", level=2)
        for item in analysis.get("chronology", []):
            doc.add_paragraph(f"• {item}")

        doc.add_heading("3. Court Directions & Compliance Requirements", level=2)
        for d in analysis.get("court_directions", []):
            doc.add_paragraph(f"• {d}")

        doc.add_heading("4. Para-Wise Response / Compliance Statement (Preliminary AI Draft)", level=2)
        doc.add_paragraph(
            f"That the deponent, representing {case_record.get('concerned_division', 'the Department of Water Resources')}, "
            f"submits this preliminary draft in {case_no} for review and verification by the competent authority before "
            f"filing before the Hon'ble High Court of Orissa."
        )
        doc.add_paragraph(f"Pending Departmental Action: {analysis.get('pending_action', '')}")

    doc.add_paragraph("")
    doc.add_paragraph("Note: AI-generated preliminary draft. Mandatory human officer verification required before uploading to LMS 3.0.")

    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", case_no).strip("_")
    out_path = EXPORTS_DIR / f"{safe_name}_{doc_type}.docx"
    doc.save(str(out_path))
    return out_path
