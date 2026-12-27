"""Offline CivSync category baseline. This never routes or assigns a department."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

LABELS = ("garbage", "drainage", "water", "road", "streetlight", "other")
DEFAULT_DATA = Path(__file__).resolve().parent / "data" / "category_samples.csv"


def load_samples(path: Path):
    """Validate explicit splits; reject duplicates across both splits."""
    records = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            text = row["description"].strip()
            normalized = " ".join(text.casefold().split())
            if not 10 <= len(text) <= 1000 or row["category"] not in LABELS:
                raise ValueError(f"Invalid description/label: {row['id']}")
            if row["split"] not in {"train", "test"} or not row.get("source"):
                raise ValueError(f"Invalid split/source: {row['id']}")
            if normalized in seen:
                raise ValueError(f"Duplicate description: {row['id']}")
            seen.add(normalized)
            records.append({**row, "description": text})
    for split in ("train", "test"):
        if set(r["category"] for r in records if r["split"] == split) != set(LABELS):
            raise ValueError(f"Missing category in {split}")
    return records


def build_category_model():
    # Optional research dependencies are deliberately outside Django requirements.
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    return Pipeline([
        ("features", FeatureUnion([
            ("words", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("characters", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
        ])),
        ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
    ])


def evaluate(data_path: Path):
    import sklearn
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

    records = load_samples(data_path)
    train = [row for row in records if row["split"] == "train"]
    test = [row for row in records if row["split"] == "test"]
    model = build_category_model()
    model.fit([r["description"] for r in train], [r["category"] for r in train])
    actual = [r["category"] for r in test]
    predicted = model.predict([r["description"] for r in test])
    result = {
        "method": "word and character TF-IDF with logistic regression",
        "dataset_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "dataset_kind": "synthetic authored examples only; not field reports",
        "sklearn_version": sklearn.__version__,
        "train_count": len(train),
        "test_count": len(test),
        "train_by_category": dict(Counter(r["category"] for r in train)),
        "test_by_category": dict(Counter(actual)),
        "accuracy": float(accuracy_score(actual, predicted)),
        "classification_report": classification_report(actual, predicted, labels=LABELS, output_dict=True, zero_division=0),
        "confusion_matrix_labels": list(LABELS),
        "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist(),
        "errors": [{"id": row["id"], "expected": actual[i], "predicted": str(predicted[i])} for i, row in enumerate(test) if actual[i] != predicted[i]],
        "limitations": "Synthetic-only sanity check, small holdout, not representative of actual citizen complaints. No deployment or routing.",
    }
    return model, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--metrics-out", type=Path, help="Optional JSON evaluation path")
    parser.add_argument("--model-out", type=Path, help="Optional local trusted model file (do not commit the binary)")
    args = parser.parse_args()
    model, metrics = evaluate(args.data)
    serialized = json.dumps(metrics, indent=2, ensure_ascii=False)
    print(serialized)
    if args.metrics_out:
        args.metrics_out.write_text(serialized + "\n", encoding="utf-8")
    if args.model_out:
        import joblib
        joblib.dump(model, args.model_out)


if __name__ == "__main__":
    main()
