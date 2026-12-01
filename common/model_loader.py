import json
from pathlib import Path

import joblib
import numpy as np


ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = ROOT / "models" / "model.joblib"
METADATA_PATH = ROOT / "models" / "model_metadata.json"


class ModelLoader:
    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(MODEL_PATH)

        if not METADATA_PATH.exists():
            raise FileNotFoundError(METADATA_PATH)

        self.model = joblib.load(MODEL_PATH)

        with open(METADATA_PATH) as file:
            self.metadata = json.load(file)

        self.feature_count = self.metadata["feature_count"]

        if self.model.n_features_in_ != self.feature_count:
            raise ValueError("Model and metadata feature counts differ")

    def predict(self, instances):
        array = np.asarray(instances, dtype=np.float64)

        if array.ndim != 2:
            raise ValueError("Input must be a two-dimensional array")

        if array.shape[1] != self.feature_count:
            raise ValueError(
                f"Expected {self.feature_count} features, "
                f"received {array.shape[1]}"
            )

        if not np.isfinite(array).all():
            raise ValueError("Input contains non-finite values")

        predictions = self.model.predict(array).astype(int)

        probabilities = self.model.predict_proba(array)

        return {
            "predictions": predictions.tolist(),
            "probabilities": probabilities.tolist(),
        }


model_loader = ModelLoader()
