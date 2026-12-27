"""Dashboard analytics and built-in sample contract routes."""
import json
from collections import Counter
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from api.auth_routes import get_current_user
from api.config import SAMPLES_DIR
from api.database import get_db

router = APIRouter(prefix="/api", tags=["Analytics & Samples"])


@router.get("/analytics/summary")
def analytics_summary(current_user: Dict[str, Any] = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, title, document_type, status, risk_score, risk_level,
                   word_count, entities_json, clauses_json, risk_flags_json, created_at
            FROM documents
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (current_user["id"],),
        ).fetchall()

        audit_rows = conn.execute(
            """
            SELECT action, target_id, created_at
            FROM audit_logs
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 8
            """,
            (current_user["id"],),
        ).fetchall()

    total_docs = len(rows)
    if total_docs == 0:
        return {
            "total_documents": 0,
            "average_risk_score": 0,
            "high_risk_count": 0,
            "total_clauses_detected": 0,
            "total_entities_extracted": 0,
            "risk_distribution": [
                {"name": "Low", "value": 0, "color": "#0F5C5C"},
                {"name": "Medium", "value": 0, "color": "#B45309"},
                {"name": "High", "value": 0, "color": "#B91C1C"},
            ],
            "document_types": [],
            "top_clauses": [],
            "status_breakdown": [],
            "recent_documents": [],
            "recent_activity": [dict(r) for r in audit_rows],
        }

    risk_counts = Counter()
    doc_type_counts = Counter()
    clause_counts = Counter()
    status_counts = Counter()
    risk_sum = 0
    total_clauses = 0
    total_entities = 0

    for row in rows:
        risk_counts[row["risk_level"]] += 1
        doc_type_counts[row["document_type"]] += 1
        status_counts[row["status"]] += 1
        risk_sum += row["risk_score"]

        clauses = json.loads(row["clauses_json"])
        total_clauses += len(clauses)
        for clause in clauses:
            clause_counts[clause["label"]] += 1

        entities = json.loads(row["entities_json"])
        parties = entities.get("parties", {}).get("list", [])
        total_entities += len(parties) + len(entities.get("dates", [])) + len(entities.get("amounts", []))

    recent_docs = [
        {
            "id": r["id"],
            "title": r["title"],
            "document_type": r["document_type"],
            "status": r["status"],
            "risk_score": r["risk_score"],
            "risk_level": r["risk_level"],
            "word_count": r["word_count"],
            "created_at": r["created_at"],
        }
        for r in rows[:6]
    ]

    return {
        "total_documents": total_docs,
        "average_risk_score": round(risk_sum / total_docs, 1),
        "high_risk_count": risk_counts.get("high", 0),
        "total_clauses_detected": total_clauses,
        "total_entities_extracted": total_entities,
        "risk_distribution": [
            {"name": "Low", "value": risk_counts.get("low", 0), "color": "#0F5C5C"},
            {"name": "Medium", "value": risk_counts.get("medium", 0), "color": "#B45309"},
            {"name": "High", "value": risk_counts.get("high", 0), "color": "#B91C1C"},
        ],
        "document_types": [
            {"name": name, "count": count} for name, count in doc_type_counts.most_common(6)
        ],
        "top_clauses": [
            {"name": name, "count": count} for name, count in clause_counts.most_common(7)
        ],
        "status_breakdown": [
            {"name": name.title(), "count": count} for name, count in status_counts.most_common()
        ],
        "recent_documents": recent_docs,
        "recent_activity": [dict(r) for r in audit_rows],
    }


_SAMPLE_CATALOG: List[Dict[str, str]] = [
    {
        "id": "msa",
        "title": "Apex–Northstar Master Services Agreement",
        "filename": "master_services_agreement.txt",
        "category": "Master Services Agreement",
    },
    {
        "id": "nda",
        "title": "Mutual Non-Disclosure Agreement (Meridian & Helios)",
        "filename": "nda_agreement.txt",
        "category": "Non-Disclosure Agreement (NDA)",
    },
    {
        "id": "offer",
        "title": "Senior Engineer Employment Offer Letter",
        "filename": "employment_offer_letter.txt",
        "category": "Employment / Offer Letter",
    },
]


@router.get("/samples")
def list_samples():
    items = []
    for entry in _SAMPLE_CATALOG:
        path = SAMPLES_DIR / entry["filename"]
        if path.exists():
            items.append({**entry, "size_bytes": path.stat().st_size})
    return {"samples": items}


@router.get("/samples/{sample_id}")
def get_sample(sample_id: str):
    match = next((s for s in _SAMPLE_CATALOG if s["id"] == sample_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Sample contract not found.")
    path = SAMPLES_DIR / match["filename"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample contract file is missing.")
    return {**match, "text": path.read_text(encoding="utf-8")}
