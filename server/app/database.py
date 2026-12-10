import json
import sqlite3
from typing import Any, Dict, List, Optional
from app.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_no TEXT PRIMARY KEY,
                folder_name TEXT NOT NULL,
                category TEXT NOT NULL,
                court_name TEXT NOT NULL,
                office_name TEXT NOT NULL,
                concerned_division TEXT NOT NULL,
                petitioner TEXT DEFAULT '',
                judge_name TEXT DEFAULT '',
                status TEXT NOT NULL,
                next_hearing_date TEXT NOT NULL,
                days_left TEXT NOT NULL,
                priority TEXT NOT NULL,
                referred_case TEXT DEFAULT '',
                pdf_path TEXT NOT NULL,
                documents_json TEXT NOT NULL,
                ai_analysis_json TEXT NOT NULL,
                extracted_pdf_text TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_meta (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                last_sync_at TEXT NOT NULL,
                source_mode TEXT NOT NULL,
                total_cases_synced INTEGER NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def upsert_case(record: Dict[str, Any]) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO cases (
                case_no, folder_name, category, court_name, office_name,
                concerned_division, petitioner, judge_name, status,
                next_hearing_date, days_left, priority, referred_case,
                pdf_path, documents_json, ai_analysis_json, extracted_pdf_text, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(case_no) DO UPDATE SET
                folder_name = excluded.folder_name,
                category = excluded.category,
                court_name = excluded.court_name,
                office_name = excluded.office_name,
                concerned_division = excluded.concerned_division,
                petitioner = excluded.petitioner,
                judge_name = excluded.judge_name,
                status = excluded.status,
                next_hearing_date = excluded.next_hearing_date,
                days_left = excluded.days_left,
                priority = excluded.priority,
                referred_case = excluded.referred_case,
                pdf_path = excluded.pdf_path,
                documents_json = excluded.documents_json,
                ai_analysis_json = excluded.ai_analysis_json,
                extracted_pdf_text = excluded.extracted_pdf_text,
                updated_at = excluded.updated_at
            """,
            (
                record["case_no"],
                record["folder_name"],
                record["category"],
                record["court_name"],
                record["office_name"],
                record["concerned_division"],
                record.get("petitioner", ""),
                record.get("judge_name", ""),
                record["status"],
                record["next_hearing_date"],
                record["days_left"],
                record["priority"],
                record.get("referred_case", ""),
                record["pdf_path"],
                json.dumps(record.get("documents", []), ensure_ascii=False),
                json.dumps(record.get("ai_analysis", {}), ensure_ascii=False),
                record.get("extracted_pdf_text", ""),
                record["updated_at"],
            ),
        )
        conn.commit()
    finally:
        conn.close()


def delete_stale_folder_cases(folder_name: str, active_case_no: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "DELETE FROM cases WHERE folder_name = ? AND case_no != ?",
            (folder_name, active_case_no),
        )
        conn.commit()
    finally:
        conn.close()


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    data = dict(row)
    data["documents"] = json.loads(data.pop("documents_json", "[]"))
    data["ai_analysis"] = json.loads(data.pop("ai_analysis_json", "{}"))
    return data


def list_cases(
    search: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    division: Optional[str] = None,
) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        query = "SELECT * FROM cases WHERE 1=1"
        params: List[Any] = []
        if search:
            like = f"%{search.strip()}%"
            query += " AND (case_no LIKE ? OR petitioner LIKE ? OR concerned_division LIKE ? OR status LIKE ?)"
            params.extend([like, like, like, like])
        if category and category.upper() != "ALL":
            query += " AND UPPER(category) = UPPER(?)"
            params.append(category.strip())
        if priority and priority.upper() != "ALL":
            query += " AND UPPER(priority) = UPPER(?)"
            params.append(priority.strip())
        if division and division.upper() != "ALL":
            query += " AND (concerned_division LIKE ? OR office_name LIKE ?)"
            like_div = f"%{division.strip()}%"
            params.extend([like_div, like_div])

        query += " ORDER BY CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, case_no ASC"
        rows = conn.execute(query, params).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_case(case_no: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM cases WHERE case_no = ?", (case_no,)).fetchone()
        if not row:
            # Fallback: normalized match ignoring spaces
            normalized = case_no.replace(" ", "").lower()
            rows = conn.execute("SELECT * FROM cases").fetchall()
            for r in rows:
                if r["case_no"].replace(" ", "").lower() == normalized:
                    return _row_to_dict(r)
            return None
        return _row_to_dict(row)
    finally:
        conn.close()


def update_sync_meta(last_sync_at: str, source_mode: str, total_cases_synced: int) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO sync_meta (id, last_sync_at, source_mode, total_cases_synced)
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                last_sync_at = excluded.last_sync_at,
                source_mode = excluded.source_mode,
                total_cases_synced = excluded.total_cases_synced
            """,
            (last_sync_at, source_mode, total_cases_synced),
        )
        conn.commit()
    finally:
        conn.close()


def get_sync_meta() -> Dict[str, Any]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM sync_meta WHERE id = 1").fetchone()
        if not row:
            return {
                "last_sync_at": "Not synced yet",
                "source_mode": "Local Case Folder Adapter (LMS API-Ready)",
                "total_cases_synced": 0,
            }
        return dict(row)
    finally:
        conn.close()
