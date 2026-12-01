from pathlib import Path
import hashlib
import json

import joblib
import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DATA = PROJECT_ROOT.parent / "mlops-cicd-pipeline" / "data" / "raw"

MODEL_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODEL_DIR / "model.joblib"
METADATA_PATH = MODEL_DIR / "model_metadata.json"

TARGET = "target"


def sha256_file(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)

    return digest.hexdigest()


def main():
    train_path = SOURCE_DATA / "train.csv"
    test_path = SOURCE_DATA / "test.csv"

    if not train_path.exists() or not test_path.exists():
        raise FileNotFoundError("Original training datasets not found")

    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)

    if TARGET not in train_df or TARGET not in test_df:
        raise ValueError("Target column missing")

    feature_columns = [
        column for column in train_df.columns if column != TARGET
    ]

    if feature_columns != [
        column for column in test_df.columns if column != TARGET
    ]:
        raise ValueError("Training and testing features do not match")

    X_train = train_df[feature_columns]
    y_train = train_df[TARGET]

    X_test = test_df[feature_columns]
    y_test = test_df[TARGET]

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(max_iter=1000)),
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(
            precision_score(y_test, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_test, predictions, zero_division=0)
        ),
        "f1_score": float(
            f1_score(y_test, predictions, zero_division=0)
        ),
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model_name": "breast-cancer-classifier",
        "model_type": "LogisticRegression",
        "framework": "scikit-learn",
        "preprocessing": "StandardScaler",
        "max_iter": 1000,
        "python_version": "3.12",
        "feature_count": len(feature_columns),
        "feature_columns": feature_columns,
        "target_column": TARGET,
        "classes": [int(value) for value in model.classes_],
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "training_data_sha256": sha256_file(train_path),
        "testing_data_sha256": sha256_file(test_path),
        "evaluation_metrics": metrics,
    }

    with open(METADATA_PATH, "w") as file:
        json.dump(metadata, file, indent=4)

    print("\nMODEL EXPORTED SUCCESSFULLY")
    print("===========================")
    print("Model:", MODEL_PATH)
    print("Metadata:", METADATA_PATH)
    print("Features:", len(feature_columns))
    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))

    print("\nEvaluation metrics:")
    print(json.dumps(metrics, indent=4))


if __name__ == "__main__":
    main()
