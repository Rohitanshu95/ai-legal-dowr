import re
from pathlib import Path
from typing import Any, Dict, Optional
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from app.config import EXPORTS_DIR


DOC_TITLES = {
    "requisition_letter": "INFORMATION REQUISITION LETTER TO CONCERNED DIVISION",
    "counter_affidavit": "PRELIMINARY COUNTER / SHOWCAUSE AFFIDAVIT (DRAFT)",
    "showcause_affidavit": "SHOWCAUSE AFFIDAVIT (DRAFT)",
    "compliance_affidavit": "COMPLIANCE AFFIDAVIT (DRAFT)",
    "written_instructions": "WRITTEN INSTRUCTIONS TO GOVERNMENT ADVOCATE",
    "time_petition": "TIME PETITION (DRAFT)",
    "para_wise_reply": "PARA-WISE COMMENTS / REPLY (DRAFT)",
}


def _render_custom_court_draft(doc: Document, content: str, custom_title: Optional[str]) -> None:
    """Format a chat-generated court draft with court margins and pleading alignment."""
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.25)
        section.right_margin = Inches(1.0)

    if custom_title:
        title_p = doc.add_heading(custom_title, level=2)
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    centered_markers = (
        "IN THE HIGH COURT",
        "IN THE MATTER OF:",
        "- VERSUS -",
        "VERSUS",
        "MOST RESPECTFULLY SHOWETH",
        "PRAYER",
        "VERIFICATION",
        "DEPONENT",
    )

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            doc.add_paragraph("")
            continue

        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

        upper_line = line.upper()
        if any(upper_line.startswith(m) or upper_line == m for m in centered_markers) or upper_line.endswith("ON BEHALF OF THE OPPOSITE PARTIES"):
            run.bold = True
            if "HIGH COURT" in upper_line or "VERSUS" in upper_line or upper_line in ("PRAYER", "VERIFICATION", "DEPONENT") or "ON BEHALF OF THE OPPOSITE PARTIES" in upper_line:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def generate_docx(
    case_record: Dict[str, Any],
    doc_type: str = "counter_affidavit",
    custom_content: Optional[str] = None,
    custom_title: Optional[str] = None,
) -> Path:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman" if custom_content else "Calibri"
    style.font.size = Pt(12 if custom_content else 11)

    case_no = case_record["case_no"]
    analysis = case_record.get("ai_analysis", {})
    title = custom_title or DOC_TITLES.get(doc_type, "LEGAL DRAFT DOCUMENT")

    if custom_content and custom_content.strip():
        _render_custom_court_draft(doc, custom_content.strip(), custom_title)
    else:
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
