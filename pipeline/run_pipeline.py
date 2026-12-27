"""Shared CLI pipeline runner reusing ocr.ocr_pipeline and ner.postprocess (no duplication)."""
import json
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from api.services import get_ner_model
from ner.postprocess import analyze_contract_text
from ocr.ocr_pipeline import extract_text


def run_pipeline(file_path: str) -> dict:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    if path.suffix.lower() == ".pdf":
        extracted = extract_text(str(path))
        text = extracted["text"]
    else:
        text = path.read_text(encoding="utf-8")

    return analyze_contract_text(text, nlp=get_ner_model())


if __name__ == "__main__":
    default_sample = BASE_DIR / "samples" / "master_services_agreement.txt"
    target = sys.argv[1] if len(sys.argv) > 1 else str(default_sample)
    output = run_pipeline(target)
    print(json.dumps(output, indent=2))
