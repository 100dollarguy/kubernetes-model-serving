import os

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from ray import serve
from starlette.requests import Request

MODEL_PATH = "/app/model.joblib"
MODEL_NAME = "breast-cancer-classifier"

app = FastAPI(title="Breast Cancer Classifier - Ray Serve")


@serve.deployment(
    name="BreastCancerClassifier",
    num_replicas=1,
    ray_actor_options={"num_cpus": 0.5},
)
@serve.ingress(app)
class ModelDeployment:
    def __init__(self):
        self.model = joblib.load(MODEL_PATH)

    @app.get("/health")
    async def health(self):
        return {"status": "healthy"}

    @app.post("/v1/models/breast-cancer-classifier:predict")
    async def predict(self, request: Request):
        try:
            payload = await request.json()
            instances = payload.get("instances")

            if not isinstance(instances, list) or not instances:
                raise HTTPException(
                    status_code=400,
                    detail="'instances' must be a non-empty array",
                )

            data = np.asarray(instances, dtype=float)

            if data.ndim != 2 or data.shape[1] != 30:
                raise HTTPException(
                    status_code=400,
                    detail="Each instance must contain exactly 30 features",
                )

            predictions = self.model.predict(data).tolist()

            return {"predictions": predictions}

        except HTTPException:
            raise
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))


deployment = ModelDeployment.bind()
