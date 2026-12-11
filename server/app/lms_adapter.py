from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from app.config import DATA_DIR
from app.database import delete_stale_folder_cases, list_cases, update_sync_meta, upsert_case
from app.pdf_extractor import extract_pdf_pages, parse_case_report, parse_metadata_from_case_pdfs
from app.vector_store import chunk_pages, index_case_chunks
from app.ai_engine import generate_case_analysis


EXCLUDED_DIRS = {"chroma_db", "exports", "pdfs", "__pycache__"}


def _parse_days_int(days_left: str) -> int | None:
    if days_left == "Today":
        return 0
    if days_left.endswith(" days"):
        try:
            return int(days_left.split()[0])
        except ValueError:
            return None
    return None


def _infer_priority(
    category: str,
    status: str,
    days_left: str = "",
    ai_analysis: Dict[str, Any] | None = None,
    comms: List[Dict[str, str]] | None = None,
) -> str:
    cat = category.upper()
    st = status.upper()
    ai_analysis = ai_analysis or {}
    comms = comms or []

    if "DISPOSED" in st:
        return "Low"

    days_num = _parse_days_int(days_left)
    has_urgent_ag = any(
        any(k in (c.get("subject") or "").upper() for k in ("SHOWCAUSE", "COMPLIANCE"))
        for c in comms
    )

    if (
        cat == "CONTC"
        or "SHOWCAUSE" in st
        or "CONTEMPT" in st
        or ai_analysis.get("personal_appearance_risk")
        or (days_num is not None and 0 <= days_num <= 7)
        or has_urgent_ag
    ):
        return "Critical"

    ai_prio = str(ai_analysis.get("priority", "")).strip().title()
    if ai_prio in ("Critical", "High", "Medium", "Low"):
        return ai_prio

    if cat == "EXP" or "ADMISSION" in st:
        return "High"
    return "Medium"


def _compute_days_left(next_hearing: str) -> str:
    if not next_hearing or next_hearing == "Not Scheduled":
        return "TBD"
    for fmt in ("%d %B %Y", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(next_hearing.strip(), fmt).date()
            delta = (dt - datetime.now().date()).days
            if delta == 0:
                return "Today"
            if delta > 0:
                return f"{delta} days"
            return f"{abs(delta)}d ago"
        except ValueError:
            continue
    return "Scheduled"


def _pick_primary_pdf(pdf_files: List[Path]) -> Path:
    """Prefer Order / Compliance / Rejoinder / Case Report PDF as primary view."""
    priority_keywords = ["NO ", "COMPLIANCE", "COUNTER", "REJOINDER", "55658", "Case_Report"]
    for kw in priority_keywords:
        for p in pdf_files:
            if kw.lower() in p.name.lower() and "case status" not in p.name.lower():
                return p
    return pdf_files[0]


def sync_local_cases(force_ai: bool = False) -> Dict[str, Any]:
    """
    LMS Adapter Layer (Local Case Folder Mode).
    Later, when official LMS 3.0 API access is granted, swap this function's
    data fetch source without changing database, ChromaDB, AI engine, or UI.
    """
    case_folders = [
        d for d in sorted(DATA_DIR.iterdir())
        if d.is_dir() and d.name not in EXCLUDED_DIRS
    ]

    existing_map = {c["case_no"]: c for c in list_cases()}
    existing_folders = {c.get("folder_name"): c for c in existing_map.values()}
    synced_cases: List[str] = []

    for folder in case_folders:
        pdf_files = sorted(
            [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"],
            key=lambda p: p.name.lower(),
        )
        if not pdf_files:
            continue

        # Fast skip on startup if folder is already synced with full 5-part analysis & same PDF count
        cached = existing_folders.get(folder.name)
        if (
            not force_ai
            and cached
            and cached.get("ai_analysis", {}).get("case_info")
            and cached.get("ai_analysis", {}).get("case_summary", {}).get("present_status_notes")
            and len(cached.get("documents", [])) == len(pdf_files)
        ):
            synced_cases.append(cached["case_no"])
            continue

        # Extract all PDFs strictly for this case folder first
        documents_meta: List[Dict[str, Any]] = []
        all_chunks: List[Dict[str, Any]] = []
        combined_text_parts: List[str] = []

        for pdf_file in pdf_files:
            pages, total_pages = extract_pdf_pages(pdf_file, max_pages=30)
            rel_url = f"/pdfs/{folder.name}/{pdf_file.name}"
            documents_meta.append({
                "name": pdf_file.name,
                "url_path": rel_url,
                "page_count": total_pages,
            })
            chunks = chunk_pages(pdf_file.name, pages)
            all_chunks.extend(chunks)

            doc_text = "\n".join(f"[Page {p['page']}] {p['text']}" for p in pages[:15])
            combined_text_parts.append(f"=== {pdf_file.name} ===\n{doc_text}")

        extracted_pdf_text = "\n\n".join(combined_text_parts)

        report_pdfs = [p for p in pdf_files if p.name.lower().startswith("case_report")]
        if report_pdfs:
            meta = parse_case_report(report_pdfs[0])
        else:
            meta = parse_metadata_from_case_pdfs(folder.name, extracted_pdf_text)

        case_no = meta["case_no"]
        category = meta["category"]
        delete_stale_folder_cases(folder.name, case_no)

        # Index into ChromaDB strictly isolated by case_no
        index_case_chunks(case_no=case_no, category=category, chunks=all_chunks)
        meta["documents_meta"] = documents_meta
        existing = existing_map.get(case_no)
        if existing and existing.get("ai_analysis") and existing["ai_analysis"].get("case_info") and not force_ai:
            ai_analysis = existing["ai_analysis"]
        else:
            ai_analysis = generate_case_analysis(meta, extracted_pdf_text)

        days_left = _compute_days_left(meta.get("next_hearing_date", ""))
        priority = _infer_priority(
            category=category,
            status=meta.get("status", ""),
            days_left=days_left,
            ai_analysis=ai_analysis,
            comms=meta.get("communications", []),
        )

        primary_pdf = _pick_primary_pdf(pdf_files)
        record = {
            "case_no": case_no,
            "folder_name": folder.name,
            "category": category,
            "court_name": "HIGH COURT, ORISSA, CUTTACK",
            "office_name": meta.get("office_name", ""),
            "concerned_division": meta.get("concerned_division", ""),
            "petitioner": meta.get("petitioner", ""),
            "judge_name": meta.get("judge_name", ""),
            "status": meta.get("status", "Pending"),
            "next_hearing_date": meta.get("next_hearing_date", "Not Scheduled"),
            "days_left": days_left,
            "priority": priority,
            "referred_case": meta.get("referred_case", ""),
            "pdf_path": f"/pdfs/{folder.name}/{primary_pdf.name}",
            "documents": documents_meta,
            "ai_analysis": ai_analysis,
            "extracted_pdf_text": extracted_pdf_text,
            "updated_at": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        }
        upsert_case(record)
        synced_cases.append(case_no)

    now_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    update_sync_meta(
        last_sync_at=now_str,
        source_mode="Local Case Folder Adapter (LMS 3.0 API-Ready)",
        total_cases_synced=len(synced_cases),
    )
    return {
        "synced_count": len(synced_cases),
        "cases": synced_cases,
        "last_sync_at": now_str,
    }
