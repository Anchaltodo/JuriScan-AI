"""Legal clause classification, document typing, and explainable contract risk scoring."""
import re
from typing import Any, Dict, List, Tuple

# ---------- DOCUMENT TYPE CLASSIFIER ----------
_DOC_TYPE_RULES: List[Tuple[str, List[str]]] = [
    ("Non-Disclosure Agreement (NDA)", ["non-disclosure", "confidentiality agreement", "receiving party", "disclosing party", "mutual nda"]),
    ("Employment / Offer Letter", ["offer of employment", "offer letter", "dear ", "ctc", "stipend", "probation", "internship", "base salary", "employment agreement"]),
    ("Master Services Agreement", ["master services agreement", "statement of work", "deliverables", "professional services", "service levels"]),
    ("SaaS / Software License", ["software license", "subscription", "saas", "uptime", "authorized users", "license fee", "platform access"]),
    ("Lease / Real Estate Agreement", ["lease agreement", "landlord", "tenant", "premises", "security deposit", "monthly rent"]),
    ("Vendor / Procurement Contract", ["purchase order", "supplier", "vendor agreement", "invoice", "delivery schedule"]),
    ("Consulting Agreement", ["consulting agreement", "independent contractor", "consultant", "retainer"]),
]


def classify_document_type(text: str) -> str:
    lower = text.lower()
    best_type = "General Legal Agreement"
    best_score = 0
    for doc_type, keywords in _DOC_TYPE_RULES:
        score = sum(1 for kw in keywords if kw in lower)
        if score > best_score:
            best_score = score
            best_type = doc_type
    return best_type


# ---------- CLAUSE DEFINITIONS ----------
CLAUSE_PATTERNS: List[Dict[str, Any]] = [
    {
        "category": "termination",
        "label": "Termination",
        "keywords": ["terminate", "termination", "terminated", "cancel this agreement", "termination for convenience"],
        "base_risk": 12,
    },
    {
        "category": "auto_renewal",
        "label": "Auto-Renewal",
        "keywords": ["automatically renew", "auto-renew", "automatic renewal", "successive term", "evergreen"],
        "base_risk": 14,
    },
    {
        "category": "indemnification",
        "label": "Indemnification",
        "keywords": ["indemnify", "indemnification", "hold harmless", "defend and indemnify"],
        "base_risk": 16,
    },
    {
        "category": "liability",
        "label": "Limitation of Liability",
        "keywords": ["limitation of liability", "limit of liability", "liable for any indirect", "consequential damages", "unlimited liability", "aggregate liability"],
        "base_risk": 15,
    },
    {
        "category": "confidentiality",
        "label": "Confidentiality & NDA",
        "keywords": ["confidential information", "non-disclosure", "trade secret", "proprietary information"],
        "base_risk": 6,
    },
    {
        "category": "governing_law",
        "label": "Governing Law & Jurisdiction",
        "keywords": ["governing law", "laws of the state", "jurisdiction", "arbitration", "exclusive venue"],
        "base_risk": 5,
    },
    {
        "category": "payment_terms",
        "label": "Payment Terms",
        "keywords": ["net 30", "net 45", "net 60", "invoice", "payment terms", "late fee", "interest rate", "payable within"],
        "base_risk": 8,
    },
    {
        "category": "notice_period",
        "label": "Notice Period",
        "keywords": ["days written notice", "days' notice", "days notice", "prior written notice", "notice period"],
        "base_risk": 7,
    },
    {
        "category": "ip_ownership",
        "label": "Intellectual Property",
        "keywords": ["intellectual property", "work made for hire", "assigns all right", "ownership of deliverables", "patent"],
        "base_risk": 11,
    },
    {
        "category": "non_compete",
        "label": "Non-Compete / Exclusivity",
        "keywords": ["non-compete", "non-solicitation", "exclusivity", "competing business", "restrictive covenant"],
        "base_risk": 15,
    },
]

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n{2,}")


def _split_sentences(text: str) -> List[str]:
    parts = _SENTENCE_SPLIT.split(text)
    return [" ".join(p.split()).strip() for p in parts if len(p.strip()) >= 15]


def extract_clauses(text: str) -> List[Dict[str, Any]]:
    """Classify sentences into structured legal clauses with severity assessments."""
    sentences = _split_sentences(text)
    detected: List[Dict[str, Any]] = []
    seen_pairs = set()

    for sent in sentences:
        lower = sent.lower()
        for rule in CLAUSE_PATTERNS:
            matched_kw = [kw for kw in rule["keywords"] if kw in lower]
            if not matched_kw:
                continue
            dedupe_key = (rule["category"], sent[:120].lower())
            if dedupe_key in seen_pairs:
                continue
            seen_pairs.add(dedupe_key)

            severity = "low"
            if rule["category"] == "liability" and any(w in lower for w in ["unlimited", "uncapped", "without limit"]):
                severity = "high"
            elif rule["category"] == "termination" and any(w in lower for w in ["immediate", "without cause", "sole discretion", "poor performance"]):
                severity = "high"
            elif rule["category"] == "auto_renewal":
                severity = "medium"
            elif rule["category"] == "indemnification" and ("third-party" in lower or "all claims" in lower or "losses" in lower):
                severity = "high"
            elif rule["category"] == "non_compete":
                severity = "high"
            elif rule["base_risk"] >= 12:
                severity = "medium"

            detected.append(
                {
                    "category": rule["category"],
                    "label": rule["label"],
                    "severity": severity,
                    "matched_keywords": matched_kw[:3],
                    "text": sent[:600],
                }
            )
    return detected


def extract_notice_periods(text: str) -> List[str]:
    matches = re.findall(
        r"\b\d{1,3}\s*(?:calendar\s+|business\s+)?(?:day|days|week|weeks|month|months)(?:'s|s)?\s+(?:prior\s+)?(?:written\s+)?notice\b",
        text,
        flags=re.IGNORECASE,
    )
    seen = set()
    result = []
    for m in matches:
        clean = " ".join(m.split())
        if clean.lower() not in seen:
            seen.add(clean.lower())
            result.append(clean)
    return result


def extract_governing_law(text: str) -> List[str]:
    patterns = [
        r"governed by (?:and construed in accordance with )?the laws of (?:the State of )?([A-Za-z\s]{2,40}?)(?=[.,;\n])",
        r"jurisdiction of (?:the courts of |the )?([A-Za-z\s]{2,40}?)(?=[.,;\n])",
    ]
    found: List[str] = []
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            val = " ".join(m.group(1).split()).strip(" ,;.")
            if val and val.lower() not in {x.lower() for x in found}:
                found.append(val)
    return found


def calculate_risk_score(
    text: str,
    entities: Dict[str, Any],
    clauses: List[Dict[str, Any]],
) -> Tuple[int, str, List[Dict[str, Any]]]:
    """Compute an explainable 0-100 risk score and list of specific risk flags."""
    lower = text.lower()
    score = 10  # baseline review complexity
    flags: List[Dict[str, Any]] = []
    categories_present = {c["category"] for c in clauses}

    def add_flag(code: str, title: str, severity: str, points: int, detail: str) -> None:
        nonlocal score
        score += points
        flags.append(
            {
                "code": code,
                "title": title,
                "severity": severity,
                "points": points,
                "detail": detail,
            }
        )

    # Positive/risk clause checks
    if "unlimited liability" in lower or "uncapped liability" in lower or "without limitation of liability" in lower:
        add_flag(
            "UNCAPPED_LIABILITY",
            "Uncapped or Unlimited Liability",
            "high",
            26,
            "Contract references unlimited/uncapped liability exposure without a clear monetary cap.",
        )

    if "auto_renewal" in categories_present:
        add_flag(
            "AUTO_RENEWAL",
            "Automatic Renewal Clause",
            "medium",
            14,
            "Contract may renew automatically unless notice is given before the renewal deadline.",
        )

    if "indemnification" in categories_present:
        sev = "high" if any(c["category"] == "indemnification" and c["severity"] == "high" for c in clauses) else "medium"
        add_flag(
            "INDEMNIFICATION",
            "Indemnification Obligation",
            sev,
            15 if sev == "high" else 10,
            "Contains indemnity obligations shifting third-party claim exposure between parties.",
        )

    if "non_compete" in categories_present:
        add_flag(
            "NON_COMPETE",
            "Non-Compete / Exclusivity Restriction",
            "high",
            15,
            "Restrictive covenants may limit future commercial relationships or employment mobility.",
        )

    if "termination" in categories_present:
        if any(w in lower for w in ["immediate termination", "terminate immediately", "without cause", "sole discretion"]):
            add_flag(
                "ASYMMETRIC_TERMINATION",
                "Immediate or Unilateral Termination",
                "high",
                14,
                "Permits immediate termination, termination without cause, or sole-discretion exit.",
            )
    else:
        add_flag(
            "MISSING_TERMINATION",
            "No Termination Clause Detected",
            "medium",
            12,
            "No explicit exit or termination provision was found in the contract text.",
        )

    if "governing_law" not in categories_present:
        add_flag(
            "MISSING_GOVERNING_LAW",
            "Missing Governing Law / Venue",
            "low",
            8,
            "No governing law or dispute-resolution jurisdiction was identified.",
        )

    if "liability" not in categories_present:
        add_flag(
            "MISSING_LIABILITY_CAP",
            "No Limitation of Liability Clause",
            "medium",
            10,
            "Absence of a liability cap leaves damage exposure governed only by statutory defaults.",
        )

    if not entities.get("dates"):
        add_flag(
            "MISSING_DATES",
            "No Contract Dates Extracted",
            "low",
            7,
            "Effective, signing, or expiration dates were not clearly detected.",
        )

    if "ip_ownership" in categories_present and any(w in lower for w in ["work made for hire", "assigns all right"]):
        add_flag(
            "IP_ASSIGNMENT",
            "Broad IP Assignment",
            "medium",
            9,
            "Includes work-for-hire or broad intellectual property assignment language.",
        )

    if any(w in lower for w in ["penalty", "liquidated damages", "late fee"]):
        add_flag(
            "PENALTY_TERMS",
            "Financial Penalties or Late Fees",
            "medium",
            8,
            "Mentions penalties, liquidated damages, or late-payment fee charges.",
        )

    final_score = max(0, min(100, score))
    if final_score >= 65:
        level = "high"
    elif final_score >= 35:
        level = "medium"
    else:
        level = "low"

    flags.sort(key=lambda f: ({"high": 0, "medium": 1, "low": 2}.get(f["severity"], 3), -f["points"]))
    return final_score, level, flags


def build_summary(
    doc_type: str,
    entities: Dict[str, Any],
    clauses: List[Dict[str, Any]],
    risk_score: int,
    risk_level: str,
) -> str:
    parties = entities.get("parties", {})
    party_list = parties.get("list", []) if isinstance(parties, dict) else []
    amounts = entities.get("amounts", [])
    dates = entities.get("dates", [])
    clause_labels = sorted({c["label"] for c in clauses})

    parts = [f"{doc_type} ({risk_level.upper()} risk, {risk_score}/100)."]
    if party_list:
        parts.append(f"Parties identified: {', '.join(party_list[:3])}.")
    if amounts:
        parts.append(f"Key monetary values: {', '.join(amounts[:3])}.")
    if dates:
        parts.append(f"Notable dates: {', '.join(dates[:3])}.")
    if clause_labels:
        parts.append(f"Detected clauses: {', '.join(clause_labels[:5])}.")
    return " ".join(parts)
