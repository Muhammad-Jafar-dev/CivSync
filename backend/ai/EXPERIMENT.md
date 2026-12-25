# WBS 4.7 - Offline category suggestion baseline

AI can suggest a complaint category. It must never select a department, decide responsibility, create an incident, merge reports, or bypass manual category selection. Actual routing remains category + location + responsibility rules on the backend.

## Dataset
`data/category_samples.csv` contains 156 original synthetic, manually labeled descriptions in English and Roman Urdu. Labels match demo fixture codes: garbage, drainage, water, road, streetlight, other. There are 20 training and 6 separate holdout examples per category. The split was formed before training; descriptions are distinct. No real citizen reports or personal data are included. Other is an administrator-review category, not a routing assignment.

## Method and actual results
`train.py` validates labels, lengths, splits, sources and duplicate descriptions. Word TF-IDF (unigrams/bigrams) and character TF-IDF (3-5 character ngrams) are combined with logistic regression. The vectorizers are fit only on training data.

On 25 December 2026, training ran in an isolated Python 3.12.16 research environment with scikit-learn 1.8.0 and NumPy 2.3.5:
- Training: 120 examples. Holdout: 36 examples.
- Accuracy: 32/36 = 88.9% on this synthetic holdout only. Macro F1: 0.890.
- Four errors: garbage to road, drainage to streetlight, water to road, road to other.
- See actual confusion matrix, category metrics and error IDs in `data/baseline_metrics.json`.

These numbers do NOT estimate real-world accuracy. A small, deliberately authored split may be easier than real reports. Real evaluation requires approved, anonymized data, independently reviewed labels, varied languages and a separately held-out test set. Never tune on the final holdout. Treat probabilities as uncalibrated until validated.

## Reproduce separately (not inside Django runtime)
From the repository on Windows:

    py -3.12 -m venv "$env:TEMP\civsync-ai-venv"
    & "$env:TEMP\civsync-ai-venv\Scripts\python.exe" -m pip install -r backend\ai\requirements-experiment.txt
    & "$env:TEMP\civsync-ai-venv\Scripts\python.exe" backend\ai\train.py --metrics-out "$env:TEMP\civsync-category-metrics.json" --model-out "$env:TEMP\civsync-category-baseline.joblib"

Use a separate environment. If Windows Application Control blocks numerical libraries, use an approved Linux research environment without disabling security. The optional model export is generated locally; never commit or load untrusted joblib/pickle files. Git line-ending conversion can change the dataset byte hash without changing examples.

## WBS status (research preparation)
- 4.7.1: Synthetic labeled starter dataset prepared; realistic, approved data and review pending.
- 4.7.2: TF-IDF + logistic regression trained and evaluated offline on synthetic holdout. No deployed model.
- 4.7.3: Category suggestion API pending approved contract, runtime-dependency review and model validation.
- 4.7.4: Three-second fallback to manual list pending API integration.
- 4.7.5: Related report ranking pending relevant APIs and privacy-preserving design.

Current FYP-I remains manual category and rule-based routing. This experiment adds no routes, runtime dependencies, database tables or changes to existing backend modules.
