"""SQLite database layer with WAL mode, automatic migrations, and parameterized queries."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from api.config import DATABASE_PATH


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path else DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def get_db(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Create tables and indexes idempotently."""
    with get_db(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                organization TEXT DEFAULT '',
                role TEXT NOT NULL DEFAULT 'analyst',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                filename TEXT DEFAULT '',
                source_type TEXT NOT NULL DEFAULT 'text',
                extraction_method TEXT NOT NULL DEFAULT 'direct_text',
                document_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'reviewed',
                risk_score INTEGER NOT NULL DEFAULT 0,
                risk_level TEXT NOT NULL DEFAULT 'low',
                word_count INTEGER NOT NULL DEFAULT 0,
                page_count INTEGER NOT NULL DEFAULT 1,
                raw_text TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                entities_json TEXT NOT NULL,
                clauses_json TEXT NOT NULL,
                risk_flags_json TEXT NOT NULL,
                spans_json TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_documents_user_created
                ON documents(user_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_documents_risk_level
                ON documents(user_id, risk_level);

            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                action TEXT NOT NULL,
                target_id TEXT,
                details_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS document_ai_insights (
                document_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                model TEXT NOT NULL,
                executive_summary TEXT NOT NULL,
                key_points_json TEXT NOT NULL,
                parties_obligations_json TEXT NOT NULL,
                important_clauses_json TEXT NOT NULL,
                suggested_questions_json TEXT NOT NULL,
                truncated INTEGER NOT NULL DEFAULT 0,
                disclaimer TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS document_qa_messages (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                found_in_contract INTEGER,
                citations_json TEXT NOT NULL DEFAULT '[]',
                model TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_qa_messages_doc_created
                ON document_qa_messages(document_id, user_id, created_at ASC);

            CREATE TABLE IF NOT EXISTS document_risk_explanations (
                document_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                model TEXT NOT NULL,
                overall_assessment TEXT NOT NULL,
                top_priorities_json TEXT NOT NULL,
                flag_explanations_json TEXT NOT NULL,
                truncated INTEGER NOT NULL DEFAULT 0,
                disclaimer TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )


def log_audit(
    conn: sqlite3.Connection,
    user_id: Optional[str],
    action: str,
    target_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (id, user_id, action, target_id, details_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            user_id,
            action,
            target_id,
            json.dumps(details or {}),
            utc_now_iso(),
        ),
    )


def row_to_document(row: sqlite3.Row, include_text: bool = True) -> Dict[str, Any]:
    doc: Dict[str, Any] = {
        "id": row["id"],
        "user_id": row["user_id"],
        "title": row["title"],
        "filename": row["filename"],
        "source_type": row["source_type"],
        "extraction_method": row["extraction_method"],
        "document_type": row["document_type"],
        "status": row["status"],
        "risk_score": row["risk_score"],
        "risk_level": row["risk_level"],
        "word_count": row["word_count"],
        "page_count": row["page_count"],
        "summary": row["summary"],
        "entities": json.loads(row["entities_json"]),
        "clauses": json.loads(row["clauses_json"]),
        "risk_flags": json.loads(row["risk_flags_json"]),
        "spans": json.loads(row["spans_json"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if include_text:
        doc["raw_text"] = row["raw_text"]
    return doc


def fetch_user_by_id(conn: sqlite3.Connection, user_id: str) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        "SELECT id, full_name, email, organization, role, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def fetch_user_by_email(conn: sqlite3.Connection, email: str) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        "SELECT id, full_name, email, password_hash, organization, role, created_at FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    return dict(row) if row else None


def list_documents_for_user(
    conn: sqlite3.Connection,
    user_id: str,
    search: str = "",
    risk_level: str = "",
    status: str = "",
    document_type: str = "",
    sort_by: str = "created_at",
    sort_dir: str = "desc",
) -> List[Dict[str, Any]]:
    allowed_sort = {
        "created_at": "created_at",
        "updated_at": "updated_at",
        "risk_score": "risk_score",
        "title": "title",
        "word_count": "word_count",
    }
    order_col = allowed_sort.get(sort_by, "created_at")
    order_dir = "ASC" if sort_dir.lower() == "asc" else "DESC"

    clauses = ["user_id = ?"]
    params: List[Any] = [user_id]

    if search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(title LIKE ? OR filename LIKE ? OR document_type LIKE ? OR raw_text LIKE ? OR summary LIKE ?)"
        )
        params.extend([like, like, like, like, like])

    if risk_level.strip() and risk_level.lower() != "all":
        clauses.append("risk_level = ?")
        params.append(risk_level.strip().lower())

    if status.strip() and status.lower() != "all":
        clauses.append("status = ?")
        params.append(status.strip().lower())

    if document_type.strip() and document_type.lower() != "all":
        clauses.append("document_type = ?")
        params.append(document_type.strip())

    where_sql = " AND ".join(clauses)
    rows = conn.execute(
        f"""
        SELECT * FROM documents
        WHERE {where_sql}
        ORDER BY {order_col} {order_dir}
        """,
        params,
    ).fetchall()
    return [row_to_document(r, include_text=False) for r in rows]


def _row_to_ai_insights(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "document_id": row["document_id"],
        "model": row["model"],
        "executive_summary": row["executive_summary"],
        "key_points": json.loads(row["key_points_json"]),
        "parties_and_obligations": json.loads(row["parties_obligations_json"]),
        "important_clauses": json.loads(row["important_clauses_json"]),
        "suggested_questions": json.loads(row["suggested_questions_json"]),
        "truncated": bool(row["truncated"]),
        "disclaimer": row["disclaimer"],
        "generated_at": row["generated_at"],
    }


def get_ai_insights(conn: sqlite3.Connection, document_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        """
        SELECT * FROM document_ai_insights
        WHERE document_id = ? AND user_id = ?
        """,
        (document_id, user_id),
    ).fetchone()
    return _row_to_ai_insights(row) if row else None


def upsert_ai_insights(
    conn: sqlite3.Connection,
    document_id: str,
    user_id: str,
    insights: Dict[str, Any],
) -> Dict[str, Any]:
    generated_at = utc_now_iso()
    conn.execute(
        """
        INSERT INTO document_ai_insights (
            document_id, user_id, model, executive_summary, key_points_json,
            parties_obligations_json, important_clauses_json, suggested_questions_json,
            truncated, disclaimer, generated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(document_id) DO UPDATE SET
            user_id = excluded.user_id,
            model = excluded.model,
            executive_summary = excluded.executive_summary,
            key_points_json = excluded.key_points_json,
            parties_obligations_json = excluded.parties_obligations_json,
            important_clauses_json = excluded.important_clauses_json,
            suggested_questions_json = excluded.suggested_questions_json,
            truncated = excluded.truncated,
            disclaimer = excluded.disclaimer,
            generated_at = excluded.generated_at
        """,
        (
            document_id,
            user_id,
            insights["model"],
            insights["executive_summary"],
            json.dumps(insights.get("key_points", [])),
            json.dumps(insights.get("parties_and_obligations", [])),
            json.dumps(insights.get("important_clauses", [])),
            json.dumps(insights.get("suggested_questions", [])),
            1 if insights.get("truncated") else 0,
            insights["disclaimer"],
            generated_at,
        ),
    )
    row = conn.execute(
        "SELECT * FROM document_ai_insights WHERE document_id = ? AND user_id = ?",
        (document_id, user_id),
    ).fetchone()
    return _row_to_ai_insights(row)


def _row_to_qa_message(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "document_id": row["document_id"],
        "role": row["role"],
        "content": row["content"],
        "found_in_contract": None if row["found_in_contract"] is None else bool(row["found_in_contract"]),
        "citations": json.loads(row["citations_json"]),
        "model": row["model"] or "",
        "created_at": row["created_at"],
    }


def list_qa_messages(
    conn: sqlite3.Connection,
    document_id: str,
    user_id: str,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM (
            SELECT *, rowid AS _rid FROM document_qa_messages
            WHERE document_id = ? AND user_id = ?
            ORDER BY created_at DESC, _rid DESC
            LIMIT ?
        )
        ORDER BY created_at ASC, _rid ASC
        """,
        (document_id, user_id, max(1, min(limit, 200))),
    ).fetchall()
    return [_row_to_qa_message(r) for r in rows]


def insert_qa_message(
    conn: sqlite3.Connection,
    document_id: str,
    user_id: str,
    role: str,
    content: str,
    found_in_contract: Optional[bool] = None,
    citations: Optional[List[str]] = None,
    model: str = "",
) -> Dict[str, Any]:
    msg_id = str(uuid.uuid4())
    created_at = utc_now_iso()
    found_val = None if found_in_contract is None else (1 if found_in_contract else 0)
    conn.execute(
        """
        INSERT INTO document_qa_messages (
            id, document_id, user_id, role, content, found_in_contract,
            citations_json, model, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            msg_id,
            document_id,
            user_id,
            role,
            content,
            found_val,
            json.dumps(citations or []),
            model,
            created_at,
        ),
    )
    row = conn.execute("SELECT * FROM document_qa_messages WHERE id = ?", (msg_id,)).fetchone()
    return _row_to_qa_message(row)


def clear_qa_messages(conn: sqlite3.Connection, document_id: str, user_id: str) -> int:
    cursor = conn.execute(
        "DELETE FROM document_qa_messages WHERE document_id = ? AND user_id = ?",
        (document_id, user_id),
    )
    return cursor.rowcount


def _row_to_risk_explanations(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "document_id": row["document_id"],
        "model": row["model"],
        "overall_assessment": row["overall_assessment"],
        "top_priorities": json.loads(row["top_priorities_json"]),
        "flag_explanations": json.loads(row["flag_explanations_json"]),
        "truncated": bool(row["truncated"]),
        "disclaimer": row["disclaimer"],
        "generated_at": row["generated_at"],
    }


def get_risk_explanations(
    conn: sqlite3.Connection,
    document_id: str,
    user_id: str,
) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        """
        SELECT * FROM document_risk_explanations
        WHERE document_id = ? AND user_id = ?
        """,
        (document_id, user_id),
    ).fetchone()
    return _row_to_risk_explanations(row) if row else None


def upsert_risk_explanations(
    conn: sqlite3.Connection,
    document_id: str,
    user_id: str,
    explanations: Dict[str, Any],
) -> Dict[str, Any]:
    generated_at = utc_now_iso()
    conn.execute(
        """
        INSERT INTO document_risk_explanations (
            document_id, user_id, model, overall_assessment, top_priorities_json,
            flag_explanations_json, truncated, disclaimer, generated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(document_id) DO UPDATE SET
            model = excluded.model,
            overall_assessment = excluded.overall_assessment,
            top_priorities_json = excluded.top_priorities_json,
            flag_explanations_json = excluded.flag_explanations_json,
            truncated = excluded.truncated,
            disclaimer = excluded.disclaimer,
            generated_at = excluded.generated_at
        WHERE document_risk_explanations.user_id = excluded.user_id
        """,
        (
            document_id,
            user_id,
            explanations["model"],
            explanations["overall_assessment"],
            json.dumps(explanations.get("top_priorities", [])),
            json.dumps(explanations.get("flag_explanations", [])),
            1 if explanations.get("truncated") else 0,
            explanations["disclaimer"],
            generated_at,
        ),
    )
    row = conn.execute(
        "SELECT * FROM document_risk_explanations WHERE document_id = ? AND user_id = ?",
        (document_id, user_id),
    ).fetchone()
    if row is None:
        raise PermissionError("Document risk explanations belong to a different user.")
    return _row_to_risk_explanations(row)
