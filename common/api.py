from fastapi import FastAPI, HTTPException

from common.model_loader import model_loader
from common.schemas import PredictionRequest, PredictionResponse


app = FastAPI(
    title="Kubernetes ML Model Serving",
    description="Common inference API for KServe, Ray Serve and BentoML",
    version="1.0.0",
)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model": model_loader.metadata["model_name"],
    }


@app.get("/metadata")
def metadata():
    return model_loader.metadata


@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    try:
        result = model_loader.predict(request.instances)
        return result

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
