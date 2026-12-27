"""Cross-platform PDF & OCR text extraction pipeline with runtime diagnostics."""
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import pdfplumber  # type: ignore
except ImportError:
    pdfplumber = None  # type: ignore

try:
    from pypdf import PdfReader  # type: ignore
except ImportError:
    PdfReader = None  # type: ignore

try:
    import pytesseract  # type: ignore
    from PIL import Image  # type: ignore
except ImportError:
    pytesseract = None  # type: ignore
    Image = None  # type: ignore


def detect_tesseract_path(configured_path: str = "") -> Optional[str]:
    """Locate the Tesseract OCR executable cross-platform without hardcoding a single OS path."""
    candidates: List[str] = []
    if configured_path:
        candidates.append(configured_path)
    env_override = os.getenv("TESSERACT_CMD", "").strip()
    if env_override:
        candidates.append(env_override)

    path_hit = shutil.which("tesseract")
    if path_hit:
        candidates.append(path_hit)

    # Common fallback installation paths across OSes
    candidates.extend(
        [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            "/usr/bin/tesseract",
            "/usr/local/bin/tesseract",
            "/opt/homebrew/bin/tesseract",
        ]
    )

    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def configure_tesseract(configured_path: str = "") -> Optional[str]:
    """Configure pytesseract if both the library and binary are available."""
    cmd = detect_tesseract_path(configured_path)
    if pytesseract is not None and cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    return cmd


def get_ocr_capabilities(configured_path: str = "") -> Dict[str, Any]:
    """Return runtime status of PDF parsing and OCR engines."""
    tess_path = configure_tesseract(configured_path)
    return {
        "pdfplumber_available": pdfplumber is not None,
        "pypdf_available": PdfReader is not None,
        "pytesseract_available": pytesseract is not None,
        "tesseract_binary": tess_path,
        "ocr_available": bool(pdfplumber is not None and pytesseract is not None and tess_path),
    }


def extract_text_from_pdf(pdf_path: str) -> Tuple[str, int]:
    """Extract embedded text from a digital PDF using pdfplumber (preferred) or pypdf fallback."""
    if pdfplumber is not None:
        chunks: List[str] = []
        page_count = 0
        with pdfplumber.open(pdf_path) as pdf:
            page_count = len(pdf.pages)
            for index, page in enumerate(pdf.pages, start=1):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    chunks.append(f"--- Page {index} ---\n{page_text}")
        return "\n\n".join(chunks), max(page_count, 1)

    if PdfReader is not None:
        reader = PdfReader(pdf_path)
        chunks = []
        for index, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                chunks.append(f"--- Page {index} ---\n{page_text}")
        return "\n\n".join(chunks), max(len(reader.pages), 1)

    raise RuntimeError(
        "No PDF extraction library is installed. Install 'pdfplumber' or 'pypdf'."
    )


def ocr_image(image_path: str) -> str:
    """Run Tesseract OCR on a single image file."""
    caps = get_ocr_capabilities()
    if not caps["pytesseract_available"] or not caps["tesseract_binary"] or Image is None:
        raise RuntimeError(
            "Tesseract OCR is not available on this host. Run via Docker or install Tesseract OCR."
        )
    with Image.open(image_path) as img:
        return pytesseract.image_to_string(img)


def ocr_scanned_pdf(pdf_path: str, resolution: int = 300) -> Tuple[str, int]:
    """Render each PDF page to an image and run Tesseract OCR."""
    caps = get_ocr_capabilities()
    if not caps["ocr_available"]:
        raise RuntimeError(
            "This PDF appears to be scanned (no selectable text), and Tesseract OCR is not "
            "installed on this host. Use Docker (tesseract-ocr pre-installed) or install Tesseract OCR."
        )

    chunks: List[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        page_count = len(pdf.pages)
        for index, page in enumerate(pdf.pages, start=1):
            image = page.to_image(resolution=resolution).original
            page_text = (pytesseract.image_to_string(image) or "").strip()
            if page_text:
                chunks.append(f"--- Page {index} ---\n{page_text}")
    return "\n\n".join(chunks), max(page_count, 1)


def extract_text(pdf_path: str) -> Dict[str, Any]:
    """Smart PDF extractor: tries digital extraction first, falls back to OCR for scanned PDFs."""
    digital_text, page_count = extract_text_from_pdf(pdf_path)
    # Strip page markers to check whether meaningful text was actually found
    cleaned = "\n".join(
        line for line in digital_text.splitlines() if not line.startswith("--- Page ")
    ).strip()

    if len(cleaned) >= 25:
        return {
            "text": digital_text,
            "page_count": page_count,
            "method": "digital_pdf",
        }

    ocr_text, ocr_pages = ocr_scanned_pdf(pdf_path)
    return {
        "text": ocr_text,
        "page_count": ocr_pages,
        "method": "ocr_tesseract",
    }
