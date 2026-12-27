"""Unified multi-currency, multi-format date, and robust legal party regex extractors."""
import re
from typing import Dict, List, Tuple

# ---------- DATE EXTRACTION ----------
_DATE_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b",
    r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s*,?\s+\d{4}\b",
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?\s*,?\s+\d{4}\b",
]


def _dedupe_preserve_order(items: List[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        clean = " ".join(item.split()).strip(" ,;.")
        key = clean.lower()
        if clean and key not in seen:
            seen.add(key)
            result.append(clean)
    return result


def extract_dates_with_spans(text: str) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    occupied: List[Tuple[int, int]] = []
    for pattern in _DATE_PATTERNS:
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            start, end = m.span()
            if any(not (end <= s or start >= e) for s, e in occupied):
                continue
            occupied.append((start, end))
            matches.append((m.group(0).strip(), start, end))
    matches.sort(key=lambda item: item[1])
    return matches


def extract_dates(text: str) -> List[str]:
    return _dedupe_preserve_order([m[0] for m in extract_dates_with_spans(text)])


# ---------- MONETARY AMOUNT EXTRACTION ----------
_AMOUNT_PATTERNS = [
    r"(?:US\$|\$|€|£|₹)\s?\d{1,3}(?:,\d{2,3})*(?:\.\d{1,2})?(?:\s?(?:million|billion|thousand|lakh|lakhs|crore|crores|M|K|B))?\b",
    r"(?:US\$|\$|€|£|₹)\s?\d+(?:\.\d{1,2})?(?:\s?(?:million|billion|thousand|lakh|lakhs|crore|crores))?\b",
    r"\b(?:USD|EUR|GBP|INR|CAD|AUD|SGD)\s?\d{1,3}(?:,\d{2,3})*(?:\.\d{1,2})?(?:\s?(?:million|billion|thousand))?\b",
    r"\b\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?\s?(?:USD|EUR|GBP|INR|CAD|AUD|SGD|dollars|rupees|euros|pounds)\b",
]


def extract_amounts_with_spans(text: str) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    occupied: List[Tuple[int, int]] = []
    for pattern in _AMOUNT_PATTERNS:
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            start, end = m.span()
            if any(not (end <= s or start >= e) for s, e in occupied):
                continue
            occupied.append((start, end))
            matches.append((m.group(0).strip(), start, end))
    matches.sort(key=lambda item: item[1])
    return matches


def extract_amounts(text: str) -> List[str]:
    return _dedupe_preserve_order([m[0] for m in extract_amounts_with_spans(text)])


# ---------- PARTY / ORGANIZATION EXTRACTION ----------
_ORG_SUFFIX_PATTERN = re.compile(
    r"\b([A-Z][A-Za-z0-9&.'’-]*(?:[ \t]+[A-Z][A-Za-z0-9&.'’-]*){0,5}[ \t]+"
    r"(?:Inc\.?|LLC|L\.L\.C\.|Ltd\.?|Limited|Pvt\.?[ \t]*Ltd\.?|Corp\.?|Corporation|LLP|GmbH|PLC|Co\.?|Company|Technologies|Solutions|Services|Group|Partners|Holdings|Bank|Labs))\b"
)

_BETWEEN_PATTERN = re.compile(
    r"\bbetween[ \t]+([A-Z][A-Za-z0-9&.,'’ \t-]{2,65}?)[ \t]+(?:\([^)]+\)[ \t]+)?and[ \t]+([A-Z][A-Za-z0-9&.,'’ \t-]{2,65}?)(?=[ \t]*\(|[ \t]*,|[ \t]*\.|[ \t]+for\b|[ \t]+dated\b|[ \t]+effective\b|\n|$)",
    flags=re.IGNORECASE,
)

_SALUTATION_PATTERN = re.compile(r"\bDear[ \t]+(?:Mr\.|Ms\.|Mrs\.|Dr\.)?[ \t]*([A-Z][a-zA-Z]+(?:[ \t]+[A-Z][a-zA-Z]+){0,3})[ \t]*,")

_PARTY_STOPWORDS = {
    "the",
    "this agreement",
    "effective date",
    "termination",
    "confidential information",
    "governing law",
    "section",
    "article",
    "page",
    "master services",
    "master services agreement",
    "professional services",
    "scope of services",
}


def _clean_party_name(raw: str) -> str:
    cleaned = re.sub(r"\s*\([^)]*\)", "", raw)
    cleaned = " ".join(cleaned.split()).strip(" ,;:-.")
    # Trim trailing boilerplate words
    cleaned = re.sub(r"\s+(?:hereinafter|referred|collectively|located|having)\b.*$", "", cleaned, flags=re.I)
    return cleaned.strip(" ,;:-.")


def _is_valid_party(name: str) -> bool:
    if len(name) < 2 or len(name) > 80:
        return False
    lower = name.lower()
    if lower in _PARTY_STOPWORDS:
        return False
    if lower.startswith(("this ", "agreement ", "section ", "master services", "scope of ")):
        return False
    if any(ch.isdigit() for ch in name) and len(name.split()) > 6:
        return False
    return bool(re.search(r"[A-Za-z]{2,}", name))


def extract_parties_with_spans(text: str) -> Tuple[List[Tuple[str, int, int]], Dict[str, object]]:
    spans: List[Tuple[str, int, int]] = []
    party_names: List[str] = []
    company = None
    candidate = None

    for m in _BETWEEN_PATTERN.finditer(text):
        for group_idx in (1, 2):
            cleaned = _clean_party_name(m.group(group_idx))
            if _is_valid_party(cleaned):
                spans.append((cleaned, m.start(group_idx), m.start(group_idx) + len(cleaned)))
                party_names.append(cleaned)

    for m in _ORG_SUFFIX_PATTERN.finditer(text):
        cleaned = _clean_party_name(m.group(1))
        if _is_valid_party(cleaned):
            spans.append((cleaned, m.start(1), m.end(1)))
            party_names.append(cleaned)
            if company is None:
                company = cleaned

    salutation = _SALUTATION_PATTERN.search(text)
    if salutation:
        cand = _clean_party_name(salutation.group(1))
        if _is_valid_party(cand):
            candidate = cand
            spans.append((cand, salutation.start(1), salutation.end(1)))
            party_names.append(cand)

    deduped = _dedupe_preserve_order(party_names)
    if company is None and deduped:
        company = deduped[0]

    # Sort & remove overlapping spans keeping earliest/longest
    spans.sort(key=lambda item: (item[1], -(item[2] - item[1])))
    filtered_spans: List[Tuple[str, int, int]] = []
    for item in spans:
        if any(not (item[2] <= s or item[1] >= e) for _, s, e in filtered_spans):
            continue
        filtered_spans.append(item)

    return filtered_spans, {
        "list": deduped,
        "company": company,
        "candidate": candidate,
    }


def extract_parties(text: str) -> Dict[str, object]:
    _, info = extract_parties_with_spans(text)
    return info
