import joblib
import numpy as np
import bentoml


@bentoml.service(
    resources={"cpu": "1", "memory": "512MiB"},
    traffic={"timeout": 30},
)
class BreastCancerClassifier:

    def __init__(self):
        self.model = joblib.load("/app/model.joblib")

    @bentoml.api(route="/v1/models/breast-cancer-classifier:predict")
    def predict(self, instances: list[list[float]]) -> dict:
        data = np.asarray(instances, dtype=float)

        if data.ndim != 2 or data.shape[1] != 30:
            raise ValueError("Each instance must contain exactly 30 features")

        return {"predictions": self.model.predict(data).tolist()}
