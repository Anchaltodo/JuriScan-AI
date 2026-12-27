"""Fixed NER smoke test using package-safe imports and graceful model fallback."""
import json
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ner.postprocess import analyze_contract_text

MODEL_PATH = BASE_DIR / "models" / "legal_ner_model"


def main() -> None:
    nlp = None
    try:
        import spacy  # type: ignore

        print("Loading model from:", MODEL_PATH)
        nlp = spacy.load(str(MODEL_PATH))
        if "sentencizer" not in nlp.pipe_names:
            nlp.add_pipe("sentencizer")
    except Exception as exc:
        print(f"spaCy model unavailable ({exc}); running hybrid regex + risk engine.")

    test_text = (
        "This Agreement is made on 12/01/2021 between Alpha Corp and Beta LLC.\n"
        "The total consideration is $1,200,000.\n"
        "This Agreement may be terminated with 30 days written notice."
    )

    result = analyze_contract_text(test_text, nlp=nlp)
    print("\nStructured JSON Output:\n")
    print(json.dumps(result, indent=2))

    out_path = BASE_DIR / "sample_output.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved output to {out_path}")


if __name__ == "__main__":
    main()
