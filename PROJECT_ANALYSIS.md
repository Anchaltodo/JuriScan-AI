# Project Analysis — LexiScan-Auto

> **Phase 1 Audit Report** | Audited on `2026-12-27`
> Source directory: `c:\Users\raghu\Downloads\LexiScan--Auto-main\LexiScan--Auto-main`

---

## 1. Executive Summary

**LexiScan-Auto** is a compact, backend-only Python prototype for Intelligent Legal Document Processing (IDP). It wraps a custom-trained spaCy NER model (`models/legal_ner_model`) and regex heuristics behind a single FastAPI endpoint (`POST /extract`) to extract parties, dates, monetary values, and termination clauses from contract PDFs or raw text.

While the concept and core NLP pipeline direction are solid, the current repository has **no frontend UI**, **no database or persistence**, **no authentication**, **no automated test suite**, **several critical bugs** (most notably broken OCR invocation, a hardcoded Windows Tesseract path, discarded NER predictions, and mismatched currency/party regexes), and **inaccurate documentation** relative to actual code behavior.

Transforming this into a portfolio-ready full-stack product requires fixing the core extraction pipeline, adding persistent storage and authentication, introducing meaningful legal-intelligence features (risk scoring, clause classification, vault CRUD, contract comparison, analytics), building a distinctive web frontend, and verifying everything end to end.

---

## 2. Repository Inventory

The archive has a double-nested root (`LexiScan--Auto-main/LexiScan--Auto-main/`), no `.git` history, and no `LICENSE` file.

| Path | Size / Role | Status |
|---|---|---|
| `api/app.py` | 82 lines — FastAPI server (`POST /extract`) | Functional prototype, multiple bugs |
| `ocr/ocr_pipeline.py` | 42 lines — `pdfplumber` + `pytesseract` extraction | Hardcoded Windows path; OCR helper unused by API |
| `ner/postprocess.py` | 62 lines — regex (`$`, `DD/MM/YYYY`) + NER `PARTY` + termination sentence extractor | Mostly ignored by `api/app.py` |
| `utils/regex_extractors.py` | 36 lines — regex (`₹`, dates, `Pvt. Ltd.` / `Dear ...`) | Used by `api/app.py`; overly narrow patterns |
| `pipeline/run_pipeline.py` | 39 lines — standalone CLI runner | Duplicates PDF extraction; missing `sample_contract.pdf` |
| `models/legal_ner_model/` | ~4.1 MB — serialized spaCy `>=3.8.11,<3.9.0` NER model | Labels: `DATE`, `PARTY`, `TERMINATION` (missing `MONEY`) |
| `ner/cuad_to_ner.py` | 46 lines — converts CUAD JSON answers to flat `text\tlabel` lines | Requires missing `data/CUAD_v1/CUAD_v1.json` |
| `ner/prepare_spacy_data.py` | 29 lines — converts `ner_data.txt` into Python list literal | Loses sentence context (`(0, len(text), label)`) |
| `ner/train_ner.py` | 67 lines — trains `spacy.blank("en")` for 10 epochs | Not transfer learning; drops context |
| `ner/evaluate_ner.py` | 42 lines — evaluates on 1 hardcoded sentence | Wrong label (`ORG` vs `PARTY`) & broken offsets |
| `ner/test_ner.py` | 38 lines — smoke test script | `UnboundLocalError` if no entities; broken import path |
| `ner/read_cuad.py` | 21 lines — dataset sanity script | Requires ignored `data/` directory |
| `basic_ner_test.py` | 31 lines — demo using `en_core_web_sm` | Model not in `requirements.txt` |
| `Dockerfile` | 19 lines — `python:3.11-slim` + `tesseract-ocr` + `poppler-utils` | Broken at runtime due to hardcoded Windows path |
| `requirements.txt` | 8 unpinned packages | `pdf2image` unused; no version pins |
| `sample_output.json` | 12 lines — sample output | Shows empty `parties: []` |
| `screenshots/` | 3 JPEGs — Swagger UI, sample response, Docker Desktop | Confirms Swagger query-param bug and missing company |
| `README.md` | 166 lines — project documentation | Uses HTML `<u>` tags; API schema differs from code |
| `NER_EXPLANATION.txt` | 41 lines — NER design notes | Claims transfer learning & `MONEY` label (inaccurate) |
| `.gitignore` | 39 lines — Python/data/logs ignore rules | Missing `node_modules/`, `dist/`, `*.db`, `.env.*` |

---

## 3. Current Architecture & Tech Stack

```
Client (Swagger UI / curl)
        │
        ▼
FastAPI (api/app.py) — POST /extract
        ├──► ocr/ocr_pipeline.py:extract_text_from_pdf()  [digital pdfplumber only]
        ├──► spaCy (models/legal_ner_model) + ner/postprocess.py  [only termination kept]
        └──► utils/regex_extractors.py  [₹ amounts, narrow dates, Pvt. Ltd./Dear regex]
        │
        ▼
JSON Response (stateless — no DB, no auth, no frontend)
```

- **Language & Runtime**: Python 3.11
- **Web Framework**: FastAPI + Uvicorn + `python-multipart`
- **NLP**: spaCy (`>=3.8.11,<3.9.0` serialized model, `HashEmbedCNN.v2` + `TransitionBasedParser.v2`)
- **PDF / OCR**: `pdfplumber`, `pytesseract`, `Pillow` (`pdf2image` installed but unused)
- **Container**: Docker (`python:3.11-slim`)
- **Frontend**: None
- **Database**: None
- **Auth / Security**: None

---

## 4. Existing Features

1. `POST /extract` accepts either an uploaded PDF file (`file`) or a raw text query parameter (`text`).
2. Digital PDF text extraction page-by-page using `pdfplumber`.
3. Custom spaCy NER model loaded once at startup (`sentencizer` added if missing).
4. Rule-based termination sentence detection (keyword match: `terminate`, `termination`, `terminated`).
5. Regex-based extraction of INR (`₹`) amounts, select date formats, and offer-letter style party names.
6. Offline CUAD preprocessing, training, evaluation, and smoke-test scripts.
7. Docker configuration installing `tesseract-ocr` and `poppler-utils`.

---

## 5. Runtime Verification Status (Phase 1 Environment Check)

Local host inspection results:
- **Python**: `3.11.7` (`C:\msys64\ucrt64\bin\python.exe`) — project dependencies (`fastapi`, `uvicorn`, `spacy`, `pdfplumber`, `pytesseract`, `pillow`, `pdf2image`, `python-multipart`) are **not currently installed** in the global environment.
- **Node.js / npm**: `v22.19.0` / `10.9.3` (ready for building a modern React/Vite frontend).
- **Tesseract OCR**: **Not installed** at `C:\Program Files\Tesseract-OCR\tesseract.exe` or on `PATH`.
- **Docker**: `docker.exe` is installed, but the Docker Desktop daemon is **not currently running**.

Because the existing project dependencies are not installed and `sample_contract.pdf` is missing, the original API server has not yet been executed in this environment. Runtime execution and full end-to-end verification will be completed in a dedicated isolated virtual environment once approved for the rebuild phases (avoiding modifying the global MSYS2 environment or original Downloads folder destructively).

---

## 6. Bugs, Defects & Limitations Identified

### Critical Bugs
1. **Hardcoded Windows Tesseract path** (`ocr/ocr_pipeline.py:8`): `pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"` breaks Linux, macOS, and Docker execution despite `Dockerfile` installing `tesseract-ocr`.
2. **OCR fallback is never called by the API** (`api/app.py:12,43`): Calls `extract_text_from_pdf()` (digital-only `pdfplumber`) instead of `extract_text()`. Scanned PDFs yield empty strings.
3. **Temp file leak on exception** (`api/app.py:39-44`): `os.remove(pdf_path)` is not inside a `finally:` block.
4. **Discarded ML NER predictions** (`api/app.py:56-74`): Calls `process_entities(doc)` but throws away `dates`, `parties`, and `amounts`, returning only `termination`.
5. **Unvalidated file uploads & unbounded memory read** (`api/app.py:38-41`): No PDF extension/MIME/magic-byte check, no file-size cap, and no empty-content check.
6. **`POST /extract` binds `text` as a query parameter** (`api/app.py:34`): Confirmed in `screenshots/swagger_ui.jpeg`; unsuitable for multi-line contracts (URL length limits).
7. **Raw internal errors returned to clients** (`api/app.py:78-82`): `except Exception as e: return {"error": str(e)}` leaks trace details.

### Functional & NLP Bugs
8. **Currency mismatch**: `utils/regex_extractors.py` only extracts `₹` (INR); `ner/postprocess.py` only extracts `$` (USD). Neither handles `€`, `£`, `USD`, `INR`, `EUR`, or words like `million`/`thousand`.
9. **Overfit party regex** (`utils/regex_extractors.py:24-25`): Only matches `... Pvt. Ltd.` and `Dear <Name>,`. Misses `LLC`, `Inc.`, `Corp.`, `LLP`, `between X and Y` clauses — confirmed by `company: null` in `screenshots/api_response.jpeg`.
10. **Broken `ner/test_ner.py`**: `structured_output` is only assigned inside `for ent in doc.ents:` (causes `UnboundLocalError` on empty predictions), and `from postprocess import ...` fails from repo root.
11. **Invalid `ner/evaluate_ner.py`**: Evaluates on 1 hardcoded sentence using label `"ORG"` (model only knows `DATE`, `PARTY`, `TERMINATION`) with off-by-one character spans. The README metrics (`~0.78 / ~0.75 / ~0.76`) are not reproducible from the committed code.
12. **Training/documentation mismatch**: `models/legal_ner_model/meta.json` has no `MONEY` label and was trained from `spacy.blank("en")` on isolated spans `(0, len(text), label)` with zero sentence context — not fine-tuned transfer learning as claimed in `NER_EXPLANATION.txt`.
13. **Schema mismatch with README**: README shows uppercase `PARTY`, `DATE`, `AMOUNT`, while `api/app.py` returns `parties` (dict), `dates`, `amounts`, `termination_clause`.

### Missing Production & Portfolio Requirements
14. **No frontend UI** (only FastAPI Swagger).
15. **No CORS middleware** configured.
16. **No database or document history**.
17. **No authentication or authorization**.
18. **No contract risk analysis, clause classification, or document comparison**.
19. **Unpinned `requirements.txt`** and unused `pdf2image` dependency.
20. **Missing `sample_contract.pdf`** (referenced in README and `pipeline/run_pipeline.py`) and **missing `LICENSE` file**.
21. **Duplicated code** (`extract_text_from_pdf` exists in both `ocr/ocr_pipeline.py` and `pipeline/run_pipeline.py`).
22. **No `.env.example` or automated tests (`pytest`)**.

---

## 7. Security & Licensing Observations

- **No hardcoded secrets** were found in the existing repository files.
- **No `LICENSE` file** is present in the source archive; original contributors listed in `README.md` are Sharon Hanna A and Samyuktha Vijayakumar. Any customized derivative should keep appropriate attribution/notice in documentation or licenses and avoid representing original third-party code as uncredited work.
- **Do not commit** `.env`, SQLite database files (`*.db`), uploaded contract PDFs, or test account credentials.

---

## 8. Recommended Transformation Blueprint (Phases 2–6)

### Target Brand & Workspace
- **Proposed Product Name**: **VeriClause** — *Intelligent Contract Review & Legal Risk Workbench*
- **Workspace Strategy**: Copy source into a clean project folder (`C:\Users\raghu\.gemini\antigravity\scratch\vericlause`) so the original `Downloads\LexiScan--Auto-main` archive remains untouched and safe.

### Backend Enhancements (FastAPI + SQLite)
- Fix all extraction/OCR bugs (cross-platform Tesseract detection, real scanned-PDF fallback with clear runtime diagnostics, safe temp cleanup, upload validation, CORS, unified extraction engine combining spaCy Legal NER + upgraded multi-currency regex + multi-pattern party extractor).
- **Feature 1 — Contract Risk Scoring & Clause Classification**: Detect and score key legal clauses (Termination, Auto-Renewal, Indemnification, Limitation of Liability, Confidentiality/NDA, Governing Law, Payment Terms, Notice Period, IP Ownership, Non-Compete) with transparent 0–100 risk score and severity breakdown.
- **Feature 2 — JWT Authentication & User-Scoped Document Vault (SQLite)**: Register/login/profile endpoints with PBKDF2 password hashing, per-user contract storage, full CRUD, search/filter/sort, notes/status tracking, and JSON/CSV/Markdown report export.
- **Feature 3 — Side-by-Side Contract Comparison**: Compare two saved contracts across parties, effective/expiry dates, monetary values, clause coverage, and risk delta.
- **Feature 4 — Analytics Summary & Character-Level Span Offsets**: Real SQLite dashboard metrics plus exact highlight offsets so the UI renders interactive annotated contract text.
- Preserve backward compatibility on `POST /extract` alongside versioned `/api/*` routes and `/api/health`.
- Add sample contract fixtures and comprehensive `pytest` API + extractor tests.

### Frontend Redesign (React + Vite + TypeScript + Tailwind CSS)
- Distinctive editorial-legal visual identity: warm ivory canvas (`#FAF8F4`), deep ink slate (`#13222A`), forest teal primary (`#0F5C5C`), burnished amber/terracotta risk accents (`#B45309` / `#B91C1C`), serif display headings paired with crisp sans body and tabular monospace data.
- Responsive layouts (desktop sidebar, mobile bottom/drawer navigation).
- Pages: Auth (Login/Register), Executive Dashboard (charts + KPIs + recent contracts), Contract Analyzer Studio (PDF/TXT upload or paste + live pipeline states + interactive highlighted text viewer), Document Vault (filter/search/detail/export/notes), Contract Compare (side-by-side diff), and System Health & API Reference.
- Polished empty states, loading skeletons, toast notifications, error boundaries, and smooth micro-interactions.

### Documentation & QA
- `README.md`, `PROJECT_ANALYSIS.md`, `FEATURES.md`, `ARCHITECTURE.md`, `SETUP_GUIDE.md`, `.env.example`, updated `.gitignore`, and GitHub publishing guide.
- Full verification: backend tests, API smoke tests, frontend production build, live browser verification + screenshots, secret scan, and Git hygiene check.
