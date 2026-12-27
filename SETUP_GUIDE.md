# Setup Guide — VeriClause

This guide covers running VeriClause locally for development, running the automated test suite, and deploying via Docker.

---

## Prerequisites

- **Python**: 3.11+ (standard CPython recommended for full `spacy` + `pdfplumber` binary wheels)
- **Node.js**: 20+ (tested on v22.19.0) & `npm` 10+
- **Optional (for scanned-PDF OCR locally)**: [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) — pre-installed automatically in the Docker image.

---

## 1. Configure Environment Variables

Copy `.env.example` to `.env` and customize `JWT_SECRET_KEY`:

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `VeriClause` | Display name in API & health check |
| `APP_ENV` | `development` | Environment label |
| `DATABASE_PATH` | `./vericlause.db` | SQLite database file path |
| `JWT_SECRET_KEY` | *(ephemeral CSPRNG)* | Secret for signing HS256 JWT tokens |
| `JWT_EXPIRE_MINUTES` | `1440` | Token lifetime (minutes) |
| `CORS_ORIGINS` | `localhost:5173,localhost:8000` | Comma-separated allowed origins |
| `MAX_UPLOAD_MB` | `15` | Max contract upload size |
| `TESSERACT_CMD` | *(auto-detected)* | Optional override for Tesseract executable path |

> Never commit `.env` or `*.db` files to Git.

---

## 2. Backend Setup (Local)

```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Windows (MSYS2 venv)
.\.venv\bin\python.exe -m pip --version
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn api.app:app --reload --port 8000
```

Verify the backend is healthy:
- Health endpoint: `http://127.0.0.1:8000/api/health`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

> **Note for MSYS2 Python users on Windows**: Binary wheels for `cryptography`, `Pillow`, and `spacy` may be unavailable under `mingw_x86_64_ucrt`. Use the Docker image or install the pure-Python core (`fastapi>=0.110,<0.116`, `pydantic==1.10.19`, `uvicorn>=0.30,<0.35`, `python-multipart`, `pypdf`, `pytest`, `httpx`) — VeriClause automatically falls back to `pypdf` + hybrid regex/risk analysis and reports exact runtime capabilities in `/api/health`.

---

## 3. Frontend Setup (Local)

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/extract` calls directly to `http://127.0.0.1:8000`.

To build a production bundle served by FastAPI:

```bash
cd frontend
npm run build
```

---

## 4. Running Tests

```bash
# Run full backend pytest suite (unit + integration tests)
pytest -v

# Run CLI smoke test on extraction pipeline
python ner/test_ner.py

# Run pipeline on a sample contract
python pipeline/run_pipeline.py samples/master_services_agreement.txt
```

---

## 5. Full-Stack Docker Deployment (Includes Tesseract OCR + spaCy)

```bash
# Build and launch with Docker Compose
docker compose up --build
```

Then open `http://localhost:8000` (UI) or `http://localhost:8000/docs` (Swagger API).

For production, pass a strong `JWT_SECRET_KEY`:

```bash
JWT_SECRET_KEY="your-generated-secret" docker compose up --build -d
```

---

## 6. First-Time Usage

1. Open the app and click **Create Account** to register your workspace user.
2. Go to **Analyze Contract**, click one of the **Try sample** buttons (*Master Services Agreement*, *NDA*, or *Employment Offer Letter*), or upload a PDF/TXT contract.
3. Explore **Entities & Risk Flags**, **Clauses**, and the **Annotated Document** highlighter.
4. Analyze a second contract and open **Compare Drafts** for a side-by-side diff.
5. Export reports as **JSON**, **CSV**, or **Markdown**.
