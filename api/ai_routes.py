"""On-demand, JWT-authenticated Gemini AI analysis routes for individual contracts."""
import json
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.auth_routes import get_current_user
from api.database import (
    clear_qa_messages,
    get_ai_insights,
    get_db,
    get_risk_explanations,
    insert_qa_message,
    list_qa_messages,
    log_audit,
    upsert_ai_insights,
    upsert_risk_explanations,
)
from api.gemini_service import (
    LEGAL_DISCLAIMER,
    GeminiInputError,
    GeminiNotConfiguredError,
    GeminiServiceError,
    answer_contract_question,
    explain_clause,
    explain_risk_breakdown,
    get_gemini_status,
    summarize_and_analyze_clauses,
)
from api.schemas import AiExplainClauseRequest, AiQuestionRequest

router = APIRouter(prefix="/api/documents/{doc_id}/ai", tags=["AI Assistant"])


def _get_owned_document(doc_id: str, user_id: str) -> Dict[str, Any]:
    """Fetch a contract only if it belongs to the authenticated user."""
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, title, document_type, raw_text,
                   risk_score, risk_level, risk_flags_json
            FROM documents
            WHERE id = ? AND user_id = ?
            """,
            (doc_id, user_id),
        ).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )
    return dict(row)


def _raise_for_gemini_error(exc: Exception) -> None:
    if isinstance(exc, GeminiNotConfiguredError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    if isinstance(exc, GeminiInputError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from None
    if isinstance(exc, GeminiServiceError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from None
    raise exc


@router.get("/insights")
def get_document_ai_state(
    doc_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Return cached AI summary/clauses and persisted Q&A history (makes no Gemini call)."""
    _get_owned_document(doc_id, current_user["id"])
    with get_db() as conn:
        insights = get_ai_insights(conn, doc_id, current_user["id"])
        messages = list_qa_messages(conn, doc_id, current_user["id"])
    return {
        "ai": get_gemini_status(),
        "insights": insights,
        "messages": messages,
    }


@router.post("/analyze")
def analyze_document_with_ai(
    doc_id: str,
    force: bool = Query(default=False),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """On-demand AI summarization and important clause extraction, cached in SQLite."""
    doc = _get_owned_document(doc_id, current_user["id"])

    if not force:
        with get_db() as conn:
            cached = get_ai_insights(conn, doc_id, current_user["id"])
        if cached:
            return {"cached": True, "insights": cached}

    try:
        result = summarize_and_analyze_clauses(
            contract_text=doc["raw_text"],
            document_type=doc["document_type"],
            title=doc["title"],
        )
    except (GeminiNotConfiguredError, GeminiInputError, GeminiServiceError) as exc:
        _raise_for_gemini_error(exc)

    with get_db() as conn:
        saved = upsert_ai_insights(conn, doc_id, current_user["id"], result)
        log_audit(
            conn,
            current_user["id"],
            "document.ai_analyze",
            doc_id,
            {"model": saved["model"], "force": force, "truncated": saved["truncated"]},
        )

    return {"cached": False, "insights": saved}


@router.post("/explain-clause")
def explain_contract_clause(
    doc_id: str,
    payload: AiExplainClauseRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Explain a single complex contract clause in simple, jargon-free English."""
    doc = _get_owned_document(doc_id, current_user["id"])
    context = f"Contract Title: {doc['title']}\nDocument Type: {doc['document_type']}"

    try:
        explanation = explain_clause(
            clause_text=payload.clause_text,
            contract_context=context,
            clause_label=payload.clause_label,
        )
    except (GeminiNotConfiguredError, GeminiInputError, GeminiServiceError) as exc:
        _raise_for_gemini_error(exc)

    with get_db() as conn:
        log_audit(
            conn,
            current_user["id"],
            "document.ai_explain_clause",
            doc_id,
            {"model": explanation["model"], "label": payload.clause_label[:80]},
        )

    return {"explanation": explanation}


@router.post("/ask")
def ask_contract_ai(
    doc_id: str,
    payload: AiQuestionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Answer a user question grounded strictly in the uploaded contract text."""
    doc = _get_owned_document(doc_id, current_user["id"])

    with get_db() as conn:
        existing_messages = list_qa_messages(conn, doc_id, current_user["id"], limit=12)

    history = [{"role": m["role"], "content": m["content"]} for m in existing_messages]

    try:
        result = answer_contract_question(
            contract_text=doc["raw_text"],
            question=payload.question,
            history=history,
            document_title=doc["title"],
        )
    except (GeminiNotConfiguredError, GeminiInputError, GeminiServiceError) as exc:
        _raise_for_gemini_error(exc)

    with get_db() as conn:
        user_msg = insert_qa_message(
            conn,
            doc_id,
            current_user["id"],
            role="user",
            content=payload.question.strip(),
        )
        assistant_msg = insert_qa_message(
            conn,
            doc_id,
            current_user["id"],
            role="assistant",
            content=result["answer"],
            found_in_contract=result["found_in_contract"],
            citations=result["citations"],
            model=result["model"],
        )
        log_audit(
            conn,
            current_user["id"],
            "document.ai_ask",
            doc_id,
            {"model": result["model"], "found_in_contract": result["found_in_contract"]},
        )

    return {
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "truncated": result["truncated"],
        "disclaimer": LEGAL_DISCLAIMER,
    }


@router.delete("/history")
def clear_contract_ai_history(
    doc_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Clear persisted Q&A chat history for a contract owned by the current user."""
    _get_owned_document(doc_id, current_user["id"])
    with get_db() as conn:
        deleted_count = clear_qa_messages(conn, doc_id, current_user["id"])
        log_audit(
            conn,
            current_user["id"],
            "document.ai_history_clear",
            doc_id,
            {"deleted_messages": deleted_count},
        )
    return {"cleared": True, "deleted_messages": deleted_count}


@router.get("/risk-explanations")
def get_document_risk_explanations(
    doc_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Return cached Gemini risk explanations for a contract (makes no Gemini call)."""
    _get_owned_document(doc_id, current_user["id"])
    with get_db() as conn:
        risk_explanations = get_risk_explanations(conn, doc_id, current_user["id"])
    return {
        "ai": get_gemini_status(),
        "risk_explanations": risk_explanations,
    }


@router.post("/explain-risks")
def explain_document_risks(
    doc_id: str,
    force: bool = Query(default=False),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """On-demand batched Gemini explanation of existing rule-based risk flags, cached in SQLite."""
    doc = _get_owned_document(doc_id, current_user["id"])

    if not force:
        with get_db() as conn:
            cached = get_risk_explanations(conn, doc_id, current_user["id"])
        if cached:
            return {"cached": True, "risk_explanations": cached}

    risk_flags = json.loads(doc.get("risk_flags_json") or "[]")
    try:
        result = explain_risk_breakdown(
            contract_text=doc["raw_text"],
            risk_flags=risk_flags,
            risk_score=int(doc["risk_score"]),
            risk_level=str(doc["risk_level"]),
            document_type=str(doc["document_type"]),
            title=str(doc["title"]),
        )
    except (GeminiNotConfiguredError, GeminiInputError, GeminiServiceError) as exc:
        _raise_for_gemini_error(exc)

    with get_db() as conn:
        saved = upsert_risk_explanations(conn, doc_id, current_user["id"], result)
        log_audit(
            conn,
            current_user["id"],
            "document.ai_explain_risks",
            doc_id,
            {
                "model": saved["model"],
                "force": force,
                "truncated": saved["truncated"],
                "flag_count": len(saved["flag_explanations"]),
            },
        )

    return {"cached": False, "risk_explanations": saved}
