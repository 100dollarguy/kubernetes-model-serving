from pathlib import Path
import hashlib
import json
import joblib
import pandas as pd
import sklearn

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = Path("/datasets")
OUTPUT = ROOT / "models" / "kserve"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    train_path = DATA / "train.csv"
    test_path = DATA / "test.csv"

    if not train_path.exists() or not test_path.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA}")

    train = pd.read_csv(train_path)
    test = pd.read_csv(test_path)

    features = [c for c in train.columns if c != "target"]

    if features != [c for c in test.columns if c != "target"]:
        raise ValueError("Training and testing features do not match")

    X_train, y_train = train[features], train["target"]
    X_test, y_test = test[features], test["target"]

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(max_iter=1000)),
    ])

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, OUTPUT / "model.joblib")

    metadata = {
        "model_name": "breast-cancer-classifier",
        "framework": "scikit-learn",
        "sklearn_version": sklearn.__version__,
        "python_version": __import__("sys").version.split()[0],
        "feature_count": len(features),
        "feature_columns": features,
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "training_data_sha256": sha256_file(train_path),
        "testing_data_sha256": sha256_file(test_path),
        "evaluation_metrics": metrics,
    }

    (OUTPUT / "model_metadata.json").write_text(
        json.dumps(metadata, indent=4)
    )

    print("Compatible model exported:", OUTPUT / "model.joblib")
    print("scikit-learn:", sklearn.__version__)
    print("Metrics:", json.dumps(metrics, indent=4))


if __name__ == "__main__":
    main()
