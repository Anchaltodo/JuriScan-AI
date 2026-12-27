# VeriClause — Intelligent Legal Contract & Risk Workbench

> End-to-end contract intelligence platform combining PDF/OCR text extraction, hybrid Legal NER + multi-currency regex extraction, 10-category clause classification, explainable 0–100 risk scoring, side-by-side contract comparison, and a JWT-authenticated private SQLite vault.

Evolved and substantially rebuilt from **LexiScan-Auto** (original repository contributors: Sharon Hanna A & Samyuktha Vijayakumar).

---

## Screenshots

| Sign In & Brand Workspace | Executive Dashboard |
|---|---|
| ![Auth Screen](screenshots/01_auth_screen.png) | ![Dashboard Overview](screenshots/02_dashboard_overview.png) |

| Contract Vault | Contract Detail & Risk Breakdown |
|---|---|
| ![Contract Vault](screenshots/03_contract_vault.png) | ![Document Detail](screenshots/04_document_detail.png) |

| Interactive Highlighted Contract | Side-by-Side Comparison |
|---|---|
| ![Annotated Document](screenshots/05_annotated_document.png) | ![Compare Contracts](screenshots/06_compare_contracts.png) |

| System & API Telemetry | Mobile Responsive Layout |
|---|---|
| ![System & API](screenshots/07_system_api.png) | ![Mobile Dashboard](screenshots/08_mobile_dashboard.png) |

---

## Key Features

- **Smart PDF & Text Ingestion**: Extracts text from digital PDFs (`pdfplumber` with `pypdf` fallback), image-scanned PDFs (automatic Tesseract OCR fallback in Docker / when Tesseract is installed), `.txt`, `.md`, and pasted contract text.
- **Unified Hybrid Entity Extraction**: Merges spaCy Legal NER predictions (`DATE`, `PARTY`, `TERMINATION`) with multi-currency (`$`, `€`, `£`, `₹`, `USD`, `EUR`, `GBP`, `INR`), multi-format date, and robust party extractors (`between X and Y`, corporate suffixes, offer-letter salutations).
- **10-Category Clause Classification & Explainable Risk Scoring (0–100)**: Detects Termination, Auto-Renewal, Indemnification, Limitation of Liability, Confidentiality/NDA, Governing Law, Payment Terms, Notice Period, IP Ownership, and Non-Compete clauses—producing severity ratings (`low`, `medium`, `high`) and itemized risk point explanations.
- **Interactive Annotated Document Viewer**: Toggle inline color-coded highlights for Parties, Dates, Monetary Amounts, and Key Clauses using exact `[start, end]` character offsets.
- **Authenticated Private Contract Vault (SQLite + JWT)**: Salted PBKDF2-HMAC-SHA256 password hashing, HS256 JWT sessions, strict per-user isolation, full-text search, risk/status filters, reviewer status & counsel notes workflow, and audit logging.
- **Side-by-Side Contract Comparison**: Compare any two saved contracts across risk score delta, parties, monetary terms, clause coverage, and risk flags.
- **Multi-Format Export & Built-in Samples**: Download structured reports in **JSON**, **CSV**, or **Markdown (`.md`)**, and test immediately with 3 bundled sample agreements (*Master Services Agreement*, *Mutual NDA*, *Employment Offer Letter*).
- **Live System & API Telemetry**: Real-time `/api/health` panel showing OCR, PDF parser, and NER model load status.

---

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS, Recharts, Lucide Icons
- **Backend**: FastAPI, Uvicorn, Pydantic, Python 3.11
- **NLP / Document Processing**: spaCy (`>=3.8.11,<3.9.0` custom Legal NER model), `pdfplumber`, `pypdf`, `pytesseract`, Pillow, custom regex + risk engine
- **Persistence & Security**: SQLite (WAL mode, parameterized queries), PBKDF2-HMAC-SHA256, HS256 JWT
- **Testing & DevOps**: `pytest`, `httpx`, Playwright E2E verification, multi-stage `Dockerfile`, `docker-compose.yml`

---

## Quick Start

### Local Development

```bash
# 1. Backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn api.app:app --reload --port 8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` (UI) or `http://127.0.0.1:8000/docs` (Swagger API).

### Full-Stack Docker (Includes Tesseract OCR + spaCy)

```bash
docker compose up --build
```

Visit `http://localhost:8000`.

### Run Tests

```bash
pytest -v
```

---

## Documentation Suite

- [PROJECT_ANALYSIS.md](PROJECT_ANALYSIS.md) — Phase 1 audit of the original LexiScan-Auto repository
- [FEATURES.md](FEATURES.md) — Detailed breakdown of platform capabilities and risk-scoring rules
- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture diagram, schema, and security design
- [SETUP_GUIDE.md](SETUP_GUIDE.md) — Full environment configuration, local/Docker setup, and testing instructions

---

## Credits & Attribution

This project is an extensively redesigned and expanded derivative of **LexiScan-Auto**.
Original contributors credited in the source repository:
- **Sharon Hanna A**
- **Samyuktha Vijayakumar**

See the original repository license requirements before redistributing publicly (no `LICENSE` file was bundled with the source archive).
