from pydantic import BaseModel, ConfigDict, Field


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instances: list[list[float]] = Field(
        min_length=1,
        description="Batch of 30-feature input vectors",
    )


class PredictionResponse(BaseModel):
    predictions: list[int]
    probabilities: list[list[float]]
