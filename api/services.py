"""Shared NER model loader and contract file ingestion helpers."""
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import HTTPException, UploadFile, status

from api.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB, MODEL_PATH
from ocr.ocr_pipeline import extract_text

_nlp_instance: Optional[Any] = None
_ner_load_error: Optional[str] = None
_ner_loaded = False


def get_ner_model() -> Optional[Any]:
    """Load the custom spaCy Legal NER model once, degrading gracefully if spaCy isn't installed."""
    global _nlp_instance, _ner_load_error, _ner_loaded
    if _ner_loaded:
        return _nlp_instance
    _ner_loaded = True
    try:
        import spacy  # type: ignore

        if not MODEL_PATH.exists():
            _ner_load_error = f"Model directory not found at {MODEL_PATH}"
            return None
        model = spacy.load(str(MODEL_PATH))
        if "sentencizer" not in model.pipe_names:
            model.add_pipe("sentencizer")
        _nlp_instance = model
        _ner_load_error = None
    except Exception as exc:
        _nlp_instance = None
        _ner_load_error = f"{type(exc).__name__}: {exc}"
    return _nlp_instance


def get_model_metadata() -> Dict[str, Any]:
    meta_path = MODEL_PATH / "meta.json"
    labels = []
    spacy_req = None
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            labels = meta.get("labels", {}).get("ner", [])
            spacy_req = meta.get("spacy_version")
        except Exception:
            pass
    model = get_ner_model()
    return {
        "model_loaded": model is not None,
        "model_labels": labels,
        "required_spacy_version": spacy_req,
        "load_error": _ner_load_error,
    }


async def read_uploaded_contract(upload: UploadFile) -> Dict[str, Any]:
    """Validate and extract text from an uploaded PDF or plain-text contract safely."""
    filename = Path(upload.filename or "contract.pdf").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed types: PDF, TXT, MD.",
        )

    data = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size limit of {MAX_UPLOAD_MB} MB.",
        )
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if ext in {".txt", ".md"}:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="replace")
        if len(text.strip()) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded text file does not contain enough readable content.",
            )
        return {
            "filename": filename,
            "source_type": "text_file",
            "extraction_method": "direct_text",
            "page_count": max(1, len(text) // 3000 + 1),
            "text": text,
        }

    # Verify PDF magic header
    if not data.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header. Please upload a valid PDF document.",
        )

    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(data)
            tmp_path = tmp.name

        extracted = extract_text(tmp_path)
        if not extracted.get("text", "").strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No readable text could be extracted from the PDF.",
            )
        return {
            "filename": filename,
            "source_type": "pdf",
            "extraction_method": extracted["method"],
            "page_count": extracted["page_count"],
            "text": extracted["text"],
        }
    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
