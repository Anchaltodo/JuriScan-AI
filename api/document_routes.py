"""Authenticated Document Vault CRUD, upload/text analysis, comparison, and export routes."""
import csv
import io
import json
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import PlainTextResponse, Response

from api.auth_routes import get_current_user
from api.database import get_db, list_documents_for_user, log_audit, row_to_document, utc_now_iso
from api.schemas import CompareRequest, DocumentUpdateRequest, TextAnalyzeRequest
from api.services import get_ner_model, read_uploaded_contract
from ner.postprocess import analyze_contract_text

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _persist_document(
    user_id: str,
    title: str,
    filename: str,
    source_type: str,
    extraction_method: str,
    page_count: int,
    raw_text: str,
    analysis: Dict[str, Any],
) -> Dict[str, Any]:
    doc_id = str(uuid.uuid4())
    now = utc_now_iso()
    initial_status = "flagged" if analysis["risk_level"] == "high" else "reviewed"

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO documents (
                id, user_id, title, filename, source_type, extraction_method,
                document_type, status, risk_score, risk_level, word_count, page_count,
                raw_text, summary, entities_json, clauses_json, risk_flags_json, spans_json,
                notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                user_id,
                title.strip() or "Untitled Contract",
                filename,
                source_type,
                extraction_method,
                analysis["document_type"],
                initial_status,
                analysis["risk_score"],
                analysis["risk_level"],
                analysis["word_count"],
                page_count,
                raw_text,
                analysis["summary"],
                json.dumps(analysis["entities"]),
                json.dumps(analysis["clauses"]),
                json.dumps(analysis["risk_flags"]),
                json.dumps(analysis["spans"]),
                "",
                now,
                now,
            ),
        )
        log_audit(
            conn,
            user_id,
            "document.create",
            doc_id,
            {"title": title, "risk_level": analysis["risk_level"], "source_type": source_type},
        )
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return row_to_document(row, include_text=True)


@router.post("/analyze-text", status_code=status.HTTP_201_CREATED)
def analyze_text_document(
    payload: TextAnalyzeRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    analysis = analyze_contract_text(payload.text, nlp=get_ner_model())
    if not payload.save_to_vault:
        return {"saved": False, "analysis": analysis, "raw_text": payload.text}

    doc = _persist_document(
        user_id=current_user["id"],
        title=payload.title,
        filename="",
        source_type="text",
        extraction_method="direct_text",
        page_count=max(1, len(payload.text) // 3000 + 1),
        raw_text=payload.text,
        analysis=analysis,
    )
    return {"saved": True, "document": doc, "engine": analysis["engine"]}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_analyze(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    ingested = await read_uploaded_contract(file)
    analysis = analyze_contract_text(ingested["text"], nlp=get_ner_model())
    resolved_title = title.strip() or ingested["filename"].rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()

    doc = _persist_document(
        user_id=current_user["id"],
        title=resolved_title,
        filename=ingested["filename"],
        source_type=ingested["source_type"],
        extraction_method=ingested["extraction_method"],
        page_count=ingested["page_count"],
        raw_text=ingested["text"],
        analysis=analysis,
    )
    return {"saved": True, "document": doc, "engine": analysis["engine"]}


@router.get("")
def list_documents(
    search: str = Query(default=""),
    risk_level: str = Query(default=""),
    doc_status: str = Query(default="", alias="status"),
    document_type: str = Query(default=""),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    with get_db() as conn:
        docs = list_documents_for_user(
            conn,
            user_id=current_user["id"],
            search=search,
            risk_level=risk_level,
            status=doc_status,
            document_type=document_type,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
    return {"documents": docs, "total": len(docs)}


@router.post("/compare")
def compare_documents(
    payload: CompareRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    if payload.document_a_id == payload.document_b_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose two different contracts to compare.",
        )

    with get_db() as conn:
        row_a = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (payload.document_a_id, current_user["id"]),
        ).fetchone()
        row_b = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (payload.document_b_id, current_user["id"]),
        ).fetchone()

    if not row_a or not row_b:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both selected contracts were not found in your vault.",
        )

    doc_a = row_to_document(row_a, include_text=False)
    doc_b = row_to_document(row_b, include_text=False)

    def _diff_lists(a: List[str], b: List[str]) -> Dict[str, List[str]]:
        map_a = {item.lower(): item for item in a}
        map_b = {item.lower(): item for item in b}
        shared = [map_a[k] for k in map_a if k in map_b]
        only_a = [map_a[k] for k in map_a if k not in map_b]
        only_b = [map_b[k] for k in map_b if k not in map_a]
        return {"shared": shared, "only_a": only_a, "only_b": only_b}

    clauses_a = sorted({c["label"] for c in doc_a["clauses"]})
    clauses_b = sorted({c["label"] for c in doc_b["clauses"]})
    parties_a = doc_a["entities"].get("parties", {}).get("list", [])
    parties_b = doc_b["entities"].get("parties", {}).get("list", [])
    flags_a = [f["title"] for f in doc_a["risk_flags"]]
    flags_b = [f["title"] for f in doc_b["risk_flags"]]

    risk_delta = doc_b["risk_score"] - doc_a["risk_score"]
    if risk_delta > 0:
        verdict = f"{doc_b['title']} carries higher risk (+{risk_delta} points)."
    elif risk_delta < 0:
        verdict = f"{doc_a['title']} carries higher risk (+{abs(risk_delta)} points)."
    else:
        verdict = "Both contracts carry an identical risk score."

    return {
        "document_a": doc_a,
        "document_b": doc_b,
        "risk_delta": risk_delta,
        "verdict": verdict,
        "diff": {
            "parties": _diff_lists(parties_a, parties_b),
            "dates": _diff_lists(doc_a["entities"].get("dates", []), doc_b["entities"].get("dates", [])),
            "amounts": _diff_lists(doc_a["entities"].get("amounts", []), doc_b["entities"].get("amounts", [])),
            "clauses": _diff_lists(clauses_a, clauses_b),
            "risk_flags": _diff_lists(flags_a, flags_b),
        },
    }


@router.get("/{doc_id}")
def get_document(doc_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, current_user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found.")
    return {"document": row_to_document(row, include_text=True)}


@router.patch("/{doc_id}")
def update_document(
    doc_id: str,
    payload: DocumentUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, current_user["id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found.")

        updates: List[str] = ["updated_at = ?"]
        params: List[Any] = [utc_now_iso()]

        if payload.title is not None:
            updates.append("title = ?")
            params.append(payload.title.strip())
        if payload.status is not None:
            updates.append("status = ?")
            params.append(payload.status)
        if payload.notes is not None:
            updates.append("notes = ?")
            params.append(payload.notes)

        params.extend([doc_id, current_user["id"]])
        conn.execute(
            f"UPDATE documents SET {', '.join(updates)} WHERE id = ? AND user_id = ?",
            params,
        )
        changed_fields = (
            payload.model_dump(exclude_none=True)
            if hasattr(payload, "model_dump")
            else payload.dict(exclude_none=True)
        )
        log_audit(conn, current_user["id"], "document.update", doc_id, changed_fields)
        updated = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return {"document": row_to_document(updated, include_text=True)}


@router.delete("/{doc_id}")
def delete_document(doc_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id, title FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, current_user["id"]),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found.")
        conn.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, current_user["id"]))
        log_audit(conn, current_user["id"], "document.delete", doc_id, {"title": existing["title"]})
    return {"deleted": True, "id": doc_id}


@router.get("/{doc_id}/export")
def export_document(
    doc_id: str,
    fmt: str = Query(default="json", alias="format"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, current_user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found.")

    doc = row_to_document(row, include_text=True)
    safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in doc["title"]).strip("_") or "contract"
    fmt_lower = fmt.lower()

    if fmt_lower == "json":
        return Response(
            content=json.dumps(doc, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_report.json"'},
        )

    if fmt_lower == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Section", "Category / Label", "Severity", "Value"])
        for party in doc["entities"].get("parties", {}).get("list", []):
            writer.writerow(["Entity", "PARTY", "", party])
        for d in doc["entities"].get("dates", []):
            writer.writerow(["Entity", "DATE", "", d])
        for a in doc["entities"].get("amounts", []):
            writer.writerow(["Entity", "AMOUNT", "", a])
        for clause in doc["clauses"]:
            writer.writerow(["Clause", clause["label"], clause["severity"], clause["text"]])
        for flag in doc["risk_flags"]:
            writer.writerow(["Risk Flag", flag["title"], flag["severity"], flag["detail"]])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_report.csv"'},
        )

    if fmt_lower in {"md", "markdown"}:
        lines = [
            f"# VeriClause Analysis Report: {doc['title']}",
            "",
            f"- **Document Type**: {doc['document_type']}",
            f"- **Risk Score**: {doc['risk_score']}/100 ({doc['risk_level'].upper()})",
            f"- **Status**: {doc['status']}",
            f"- **Word Count**: {doc['word_count']}",
            f"- **Extraction Method**: {doc['extraction_method']}",
            "",
            "## Executive Summary",
            doc["summary"],
            "",
            "## Extracted Entities",
            f"- **Parties**: {', '.join(doc['entities'].get('parties', {}).get('list', [])) or 'None detected'}",
            f"- **Dates**: {', '.join(doc['entities'].get('dates', [])) or 'None detected'}",
            f"- **Amounts**: {', '.join(doc['entities'].get('amounts', [])) or 'None detected'}",
            f"- **Notice Periods**: {', '.join(doc['entities'].get('notice_periods', [])) or 'None detected'}",
            f"- **Governing Law**: {', '.join(doc['entities'].get('governing_law', [])) or 'None detected'}",
            "",
            "## Risk Flags",
        ]
        if doc["risk_flags"]:
            for flag in doc["risk_flags"]:
                lines.append(f"- **[{flag['severity'].upper()} | +{flag['points']}] {flag['title']}**: {flag['detail']}")
        else:
            lines.append("- No major risk flags triggered.")
        lines.extend(["", "## Detected Clauses"])
        for clause in doc["clauses"]:
            lines.append(f"- **{clause['label']}** ({clause['severity']}): {clause['text']}")
        if doc["notes"]:
            lines.extend(["", "## Reviewer Notes", doc["notes"]])
        return PlainTextResponse(
            content="\n".join(lines),
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_report.md"'},
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported export format. Use json, csv, or md.",
    )
