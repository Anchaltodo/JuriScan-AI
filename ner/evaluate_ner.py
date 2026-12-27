"""Fixed NER evaluation script matching the trained model's actual labels (DATE, PARTY, TERMINATION)."""
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

MODEL_PATH = BASE_DIR / "models" / "legal_ner_model"


def build_eval_samples():
    samples = [
        (
            "This Agreement is made on 12 January 2022 between ABC Corp and XYZ Ltd for $50,000.",
            [("12 January 2022", "DATE"), ("ABC Corp", "PARTY"), ("XYZ Ltd", "PARTY")],
        ),
        (
            "Effective Date: 04/15/2024. Northstar Technologies LLC may terminate upon 30 days written notice.",
            [("04/15/2024", "DATE"), ("Northstar Technologies LLC", "PARTY")],
        ),
    ]
    eval_data = []
    for text, target_spans in samples:
        entities = []
        for phrase, label in target_spans:
            start = text.index(phrase)
            end = start + len(phrase)
            entities.append((start, end, label))
        eval_data.append((text, {"entities": entities}))
    return eval_data


def main() -> None:
    import spacy  # type: ignore
    from spacy.scorer import Scorer  # type: ignore
    from spacy.training import Example  # type: ignore

    nlp = spacy.load(str(MODEL_PATH))
    scorer = Scorer()
    examples = []

    for text, annotations in build_eval_samples():
        doc = nlp.make_doc(text)
        example = Example.from_dict(doc, annotations)
        example.predicted = nlp(text)
        examples.append(example)

    scores = scorer.score(examples)
    print("\nNER Evaluation Metrics (Smoke Benchmark)")
    print("----------------------------------------")
    print(f"Precision: {scores['ents_p']:.2f}")
    print(f"Recall:    {scores['ents_r']:.2f}")
    print(f"F1-score:  {scores['ents_f']:.2f}")
    print("Per-type:", scores.get("ents_per_type", {}))


if __name__ == "__main__":
    main()
