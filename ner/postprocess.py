"""Unified NER + Regex post-processing pipeline with character-level highlight spans."""
from typing import Any, Dict, List, Optional, Tuple

from utils.regex_extractors import (
    extract_amounts,
    extract_amounts_with_spans,
    extract_dates,
    extract_dates_with_spans,
    extract_parties,
    extract_parties_with_spans,
)
from utils.risk_engine import (
    build_summary,
    calculate_risk_score,
    classify_document_type,
    extract_clauses,
    extract_governing_law,
    extract_notice_periods,
)


def _merge_unique(primary: List[str], secondary: List[str]) -> List[str]:
    seen = set()
    merged: List[str] = []
    for item in primary + secondary:
        clean = " ".join(str(item).split()).strip(" ,;.")
        key = clean.lower()
        if clean and key not in seen:
            seen.add(key)
            merged.append(clean)
    return merged


def _dedupe_spans(spans: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    spans_sorted = sorted(spans, key=lambda s: (s["start"], -(s["end"] - s["start"])))
    result: List[Dict[str, Any]] = []
    for span in spans_sorted:
        if span["end"] <= span["start"]:
            continue
        if any(not (span["end"] <= r["start"] or span["start"] >= r["end"]) for r in result):
            continue
        result.append(span)
    return result


def process_entities(doc: Any) -> Dict[str, Any]:
    """
    Backward-compatible helper accepting a spaCy Doc and returning structured entities.
    """
    text = doc.text
    ner_parties: List[str] = []
    ner_dates: List[str] = []
    ner_termination: List[str] = []

    for ent in getattr(doc, "ents", []):
        val = ent.text.strip()
        if not val:
            continue
        if ent.label_ == "PARTY":
            ner_parties.append(val)
        elif ent.label_ == "DATE":
            ner_dates.append(val)
        elif ent.label_ == "TERMINATION":
            ner_termination.append(val)

    dates = _merge_unique(extract_dates(text), ner_dates)
    amounts = extract_amounts(text)
    party_info = extract_parties(text)
    party_list = _merge_unique(party_info.get("list", []), ner_parties)

    clauses = extract_clauses(text)
    termination = _merge_unique(
        [c["text"] for c in clauses if c["category"] == "termination"],
        ner_termination,
    )

    return {
        "dates": dates,
        "parties": party_list,
        "amounts": amounts,
        "termination": termination,
    }


def analyze_contract_text(text: str, nlp: Optional[Any] = None) -> Dict[str, Any]:
    """
    Run the complete hybrid extraction pipeline:
    1. Optional spaCy Legal NER model inference (when installed & loaded)
    2. Multi-currency / multi-format regex extraction
    3. Clause classification (10 legal categories)
    4. Explainable contract risk scoring (0-100)
    5. Character-level span offsets for UI highlighting
    """
    normalized_text = text.replace("\r\n", "\n").strip()

    ner_parties: List[str] = []
    ner_dates: List[str] = []
    ner_termination: List[str] = []
    spans: List[Dict[str, Any]] = []
    ner_used = False

    if nlp is not None:
        try:
            doc = nlp(normalized_text[:100_000])
            ner_used = True
            for ent in doc.ents:
                val = ent.text.strip()
                if len(val) < 2:
                    continue
                if ent.label_ == "PARTY" and len(val) <= 80:
                    ner_parties.append(val)
                    spans.append(
                        {"text": val, "start": ent.start_char, "end": ent.end_char, "label": "PARTY", "source": "ner"}
                    )
                elif ent.label_ == "DATE" and len(val) <= 45:
                    ner_dates.append(val)
                    spans.append(
                        {"text": val, "start": ent.start_char, "end": ent.end_char, "label": "DATE", "source": "ner"}
                    )
                elif ent.label_ == "TERMINATION":
                    ner_termination.append(val)
        except Exception:
            ner_used = False

    # Rule-based extractors with exact spans
    date_spans = extract_dates_with_spans(normalized_text)
    amount_spans = extract_amounts_with_spans(normalized_text)
    party_spans, party_info = extract_parties_with_spans(normalized_text)

    for txt, start, end in date_spans:
        spans.append({"text": txt, "start": start, "end": end, "label": "DATE", "source": "regex"})
    for txt, start, end in amount_spans:
        spans.append({"text": txt, "start": start, "end": end, "label": "AMOUNT", "source": "regex"})
    for txt, start, end in party_spans:
        spans.append({"text": txt, "start": start, "end": end, "label": "PARTY", "source": "regex"})

    dates = _merge_unique([d[0] for d in date_spans], ner_dates)
    amounts = _merge_unique([a[0] for a in amount_spans], [])
    party_list = _merge_unique(list(party_info.get("list", [])), ner_parties)

    clauses = extract_clauses(normalized_text)
    termination = _merge_unique(
        [c["text"] for c in clauses if c["category"] == "termination"],
        ner_termination,
    )
    notice_periods = extract_notice_periods(normalized_text)
    governing_law = extract_governing_law(normalized_text)

    # Add clause highlight spans (first match of each termination / high-risk clause)
    for clause in clauses:
        if clause["severity"] == "high" or clause["category"] in {"termination", "auto_renewal"}:
            snippet = clause["text"][:140]
            idx = normalized_text.find(snippet)
            if idx != -1:
                spans.append(
                    {
                        "text": snippet,
                        "start": idx,
                        "end": idx + len(snippet),
                        "label": "CLAUSE",
                        "source": clause["category"],
                    }
                )

    entities: Dict[str, Any] = {
        "parties": {
            "list": party_list,
            "company": party_info.get("company") or (party_list[0] if party_list else None),
            "candidate": party_info.get("candidate"),
        },
        "dates": dates,
        "amounts": amounts,
        "termination_clause": termination,
        "notice_periods": notice_periods,
        "governing_law": governing_law,
    }

    doc_type = classify_document_type(normalized_text)
    risk_score, risk_level, risk_flags = calculate_risk_score(normalized_text, entities, clauses)
    summary = build_summary(doc_type, entities, clauses, risk_score, risk_level)
    word_count = len(normalized_text.split())

    return {
        "document_type": doc_type,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "word_count": word_count,
        "summary": summary,
        "entities": entities,
        "clauses": clauses,
        "risk_flags": risk_flags,
        "spans": _dedupe_spans(spans)[:200],
        "engine": {
            "ner_model_loaded": ner_used,
            "hybrid_mode": "ner+regex+risk" if ner_used else "regex+risk",
        },
    }
