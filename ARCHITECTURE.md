# Architecture — VeriClause

## System Overview

VeriClause uses a clean layered full-stack architecture with clear separation between the React presentation tier, the FastAPI application tier, the hybrid NLP/OCR extraction engine, and the SQLite persistence layer.

```mermaid
flowchart TD
    UI["React + Vite + TypeScript UI\n(Tailwind CSS, Recharts, Lucide)"]
    API["FastAPI Backend\n(CORS, Global Error Handler, Static SPA)"]
    AUTH["Auth & Security\n(PBKDF2-SHA256 + HS256 JWT)"]
    INGEST["Ingestion & OCR Pipeline\n(pdfplumber / pypdf / Tesseract OCR)"]
    NLP["Hybrid NLP & Post-Processing\n(spaCy Legal NER + Multi-Currency Regex)"]
    RISK["Risk & Clause Engine\n(10 Clause Types + 0-100 Score + Spans)"]
    DB[("SQLite Database (WAL Mode)\nusers · documents · audit_logs")]

    UI -->|REST + Bearer JWT| API
    API --> AUTH
    API --> INGEST
    INGEST --> NLP
    NLP --> RISK
    API --> DB
    RISK --> DB
```

---

## Directory Structure

```text
vericlause/
├── api/
│   ├── app.py                # FastAPI entrypoint, CORS, lifespan, /api/health, legacy /extract, SPA static mount
│   ├── config.py             # Environment-driven configuration (.env loader, no hardcoded secrets)
│   ├── database.py           # SQLite WAL connection, schema migration, parameterized queries
│   ├── security.py           # PBKDF2 password hashing & HS256 JWT sign/verify
│   ├── schemas.py            # Pydantic validation schemas
│   ├── services.py           # Safe file ingestion, magic-byte check, graceful spaCy loader
│   ├── auth_routes.py        # /api/auth/register, /login, /me
│   ├── document_routes.py    # /api/documents CRUD, upload, analyze-text, compare, export
│   └── analytics_routes.py   # /api/analytics/summary, /api/samples
├── ocr/
│   └── ocr_pipeline.py       # Cross-platform Tesseract detection + pdfplumber/pypdf digital extraction
├── ner/
│   ├── postprocess.py        # Hybrid NER + Regex + Span Offset orchestrator
│   ├── evaluate_ner.py       # Fixed evaluation script matching actual model labels
│   ├── test_ner.py           # Smoke test runner with graceful fallback
│   ├── train_ner.py          # Original CUAD training script (preserved)
│   ├── cuad_to_ner.py        # CUAD preprocessing (preserved)
│   ├── prepare_spacy_data.py # spaCy data conversion (preserved)
│   └── read_cuad.py          # CUAD reader (preserved)
├── utils/
│   ├── regex_extractors.py   # Multi-currency amounts, multi-format dates, robust party extractors
│   └── risk_engine.py        # Document type classifier, 10 clause detectors, risk scorer & summary
├── pipeline/
│   └── run_pipeline.py       # CLI runner reusing shared extraction services
├── models/
│   └── legal_ner_model/      # Serialized spaCy >=3.8.11,<3.9.0 Legal NER model
├── samples/                  # Sample contracts (MSA, NDA, Offer Letter)
├── tests/                    # Automated pytest suite (extractors, risk engine, full API)
├── frontend/                 # React 18 + Vite 6 + TypeScript + Tailwind CSS v3 + Recharts
├── screenshots/              # Verified UI screenshots
├── Dockerfile                # Multi-stage Node 22 + Python 3.11 + Tesseract OCR image
├── docker-compose.yml        # Full-stack containerized deployment
├── requirements.txt          # Backend dependencies
└── .env.example              # Safe environment variable template
```

---

## Database Schema (SQLite)

### `users`
| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID v4 |
| `full_name` | TEXT NOT NULL | Display name |
| `email` | TEXT UNIQUE | Case-insensitive unique identifier |
| `password_hash` | TEXT NOT NULL | `pbkdf2_sha256$<iters>$<salt_hex>$<hash_hex>` |
| `organization` | TEXT | Optional org/firm name |
| `role` | TEXT NOT NULL | Defaults to `analyst` |
| `created_at` | TEXT NOT NULL | UTC ISO-8601 timestamp |

### `documents`
| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID v4 |
| `user_id` | TEXT FK | References `users(id)` `ON DELETE CASCADE` |
| `title`, `filename`, `source_type`, `extraction_method` | TEXT | Source metadata |
| `document_type`, `status` | TEXT | Classification & workflow status |
| `risk_score`, `risk_level` | INT / TEXT | 0–100 score and `low` / `medium` / `high` |
| `word_count`, `page_count` | INT | Document size metrics |
| `raw_text`, `summary`, `notes` | TEXT | Full text, generated summary, counsel notes |
| `entities_json`, `clauses_json`, `risk_flags_json`, `spans_json` | TEXT | Serialized structured NLP output |
| `created_at`, `updated_at` | TEXT | UTC ISO-8601 timestamps |

### `audit_logs`
Records `id`, `user_id`, `action`, `target_id`, `details_json`, and `created_at` for traceability.

---

## Key Security Decisions
1. **No hardcoded secrets**: `JWT_SECRET_KEY` is read from the environment (ephemeral CSPRNG fallback for local dev only).
2. **Safe file uploads**: Extension whitelist (`.pdf`, `.txt`, `.md`), `%PDF` magic-byte check, size cap (`MAX_UPLOAD_MB`), and guaranteed temp-file cleanup inside `finally:`.
3. **Parameterized SQL**: Zero string interpolation of user inputs into SQL queries.
4. **Generic error boundary**: Global exception handler prevents leaking internal stack traces to clients.
5. **Graceful degradation**: If `spacy` or Tesseract OCR isn't installed in a lightweight host environment, the API remains fully operational using `pypdf` + hybrid regex/risk analysis and reports exact engine capabilities in `/api/health`.
