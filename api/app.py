"""VeriClause FastAPI application entrypoint."""
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api.ai_routes import router as ai_router
from api.analytics_routes import router as analytics_router
from api.auth_routes import router as auth_router
from api.config import (
    APP_ENV,
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
    FRONTEND_DIST_DIR,
    MAX_UPLOAD_MB,
    TESSERACT_CMD,
)
from api.database import init_db
from api.document_routes import router as document_router
from api.gemini_service import get_gemini_status
from api.services import get_model_metadata, get_ner_model, read_uploaded_contract
from ner.postprocess import analyze_contract_text
from ocr.ocr_pipeline import get_ocr_capabilities


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    # Warm up NER model lazily if available
    get_ner_model()
    yield


app = FastAPI(
    title=f"{APP_NAME} API",
    description=(
        "Intelligent Legal Contract Extraction, Clause Classification, Risk Scoring & Vault API. "
        "Evolved from LexiScan-Auto with hybrid NLP, SQLite persistence, and JWT authentication."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    # Do not leak internal stack traces or raw exception details in responses
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred while processing the request."},
    )


app.include_router(auth_router)
app.include_router(document_router)
app.include_router(ai_router)
app.include_router(analytics_router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "max_upload_mb": MAX_UPLOAD_MB,
        "ocr": get_ocr_capabilities(TESSERACT_CMD),
        "nlp": get_model_metadata(),
        "ai": get_gemini_status(),
    }


@app.post("/extract", tags=["Legacy Extraction"])
async def extract_entities(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
):
    """
    Upgraded backward-compatible extraction endpoint.
    Accepts either a PDF/TXT upload (`file`) or form-encoded contract text (`text`).
    """
    if file is not None and file.filename:
        ingested = await read_uploaded_contract(file)
        extracted_text = ingested["text"]
        method = ingested["extraction_method"]
    elif text and text.strip():
        extracted_text = text.strip()
        method = "direct_text"
    else:
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF/TXT file or provide contract text in the 'text' form field.",
        )

    analysis = analyze_contract_text(extracted_text, nlp=get_ner_model())
    return {
        "status": "success",
        "extraction_method": method,
        "document_type": analysis["document_type"],
        "risk_score": analysis["risk_score"],
        "risk_level": analysis["risk_level"],
        "summary": analysis["summary"],
        "entities": analysis["entities"],
        "clauses": analysis["clauses"],
        "risk_flags": analysis["risk_flags"],
        "engine": analysis["engine"],
    }


# Optional static serving when frontend/dist has been built (ideal for Docker/production)
if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path in {"docs", "redoc", "openapi.json", "extract"}:
            raise HTTPException(status_code=404, detail="Endpoint not found.")
        candidate = (FRONTEND_DIST_DIR / full_path).resolve()
        if candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST_DIR.resolve())):
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
