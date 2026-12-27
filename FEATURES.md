# Features — VeriClause

VeriClause transforms unstructured legal agreements into structured intelligence, explainable risk assessments, and an auditable document vault.

---

## 1. Hybrid Contract Extraction Engine
- **Smart PDF & Text Ingestion**: Supports digital PDFs (`pdfplumber` preferred with pure-Python `pypdf` fallback), image-scanned PDFs (automatic Tesseract OCR fallback when Tesseract is installed, e.g., inside Docker), `.txt`, `.md`, and direct pasted text.
- **Cross-Platform OCR Auto-Detection**: Automatically locates Tesseract via `TESSERACT_CMD`, system `PATH`, or standard OS directories instead of hardcoding a single Windows path.
- **Unified Entity Extraction**: Merges spaCy Legal NER predictions (`DATE`, `PARTY`, `TERMINATION`) with upgraded rule-based extractors (no longer discards NER output):
  - **Parties & Organizations**: Detects `between X and Y` clauses, corporate suffixes (`Inc.`, `LLC`, `Ltd.`, `Pvt. Ltd.`, `Corp.`, `LLP`, `GmbH`, `PLC`, etc.), and offer-letter salutations (`Dear <Name>,`).
  - **Dates**: ISO (`YYYY-MM-DD`), slash/dash numeric (`DD/MM/YYYY`, `MM-DD-YYYY`), and long-form (`15 January 2026`, `Mar 5, 2027`).
  - **Multi-Currency Monetary Amounts**: Extracts `$`, `US$`, `€`, `£`, `₹`, and ISO currency codes (`USD`, `EUR`, `GBP`, `INR`, `CAD`, `AUD`, `SGD`) including magnitude suffixes (`thousand`, `million`, `billion`, `lakh`, `crore`).
  - **Governing Law & Notice Periods**: Identifies applicable jurisdiction clauses and explicit notice windows (e.g., `60 days written notice`).
- **Character-Level Highlight Spans**: Returns exact `[start, end]` character offsets so the web interface highlights parties, dates, monetary values, and key clauses inline inside the original document.

## 2. Legal Clause Classification & Document Typing
Automatically classifies agreements into one of 7 contract categories (e.g., *Master Services Agreement*, *Non-Disclosure Agreement*, *Employment / Offer Letter*, *SaaS / Software License*, *Lease*, *Vendor Contract*, *Consulting Agreement*) and extracts clauses across **10 legal families**:
1. Termination
2. Auto-Renewal
3. Indemnification
4. Limitation of Liability
5. Confidentiality & NDA
6. Governing Law & Jurisdiction
7. Payment Terms
8. Notice Period
9. Intellectual Property
10. Non-Compete / Exclusivity

## 3. Explainable Risk Scoring Engine (0–100)
Every contract receives a transparent risk rating (`low`: 0–34, `medium`: 35–64, `high`: 65–100) accompanied by specific triggered flags and point contributions—including:
- Uncapped or Unlimited Liability (`+26`)
- Indemnification Obligations (`+10` / `+15`)
- Non-Compete / Exclusivity (`+15`)
- Automatic Renewal (`+14`)
- Immediate or Unilateral Termination (`+14`)
- Missing Termination Clause (`+12`)
- Missing Limitation of Liability (`+10`)
- Broad IP Assignment / Work-for-Hire (`+9`)
- Financial Penalties / Late Fees (`+8`)
- Missing Governing Law (`+8`)
- Missing Contract Dates (`+7`)

## 4. Authenticated Private Contract Vault (SQLite)
- **User Registration & Sign In**: PBKDF2-HMAC-SHA256 salted password hashing (200,000 iterations) + signed HS256 JWT access tokens.
- **Strict Per-User Isolation**: Every query, update, comparison, export, and deletion scopes records by authenticated `user_id`.
- **Full CRUD & Review Workflow**: Search full text and metadata, filter by risk level/status, sort by date/risk/title/word count, update status (`draft`, `reviewed`, `flagged`, `approved`, `archived`), and save counsel review notes.
- **Audit Logging**: Records account registrations, logins, document creation, updates, and deletions in `audit_logs`.

## 5. Side-by-Side Contract Comparison
Compare any two saved contracts to see:
- Risk score delta and plain-English comparison verdict.
- Three-column diff (*Only in A*, *Shared in Both*, *Only in B*) across **Risk Flags**, **Clause Coverage**, **Parties**, and **Monetary Values**.

## 6. Multi-Format Export & Built-In Samples
- Export any analyzed contract report as **JSON**, **CSV**, or **Markdown (`.md`)**.
- Load 3 realistic sample contracts directly in the Analyzer Studio (*Master Services Agreement*, *Mutual NDA*, *Employment Offer Letter*).

## 7. Portfolio Analytics Dashboard & System Telemetry
- Live KPI cards (*Contracts Analyzed*, *Average Risk Score*, *High-Risk Flagged*, *Clauses Classified*).
- Interactive Recharts visualizations (*Risk Distribution* donut chart and *Top Clause Families* horizontal bar chart).
- Real-time `/api/health` panel showing API version, upload cap, PDF/OCR engine readiness, and NER model load state.
