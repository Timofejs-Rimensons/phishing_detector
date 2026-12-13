import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.model_loader import LoadedModel, load_model
from app.schemas import (
    BatchPredictRequest,
    BatchPredictResponse,
    HealthResponse,
    Prediction,
    PredictRequest,
    VersionResponse,
)
from cleaning import clean_text

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION"
logger = logging.getLogger("phishing_api")


def read_api_version() -> str:
    try:
        return VERSION_FILE.read_text().strip()
    except OSError:
        return "unknown"


@asynccontextmanager
async def lifespan(app: FastAPI):
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level=log_level, format="%(message)s")
    logger.setLevel(log_level)

    loaded = load_model(Path(os.getenv("MODEL_DIR", "model")))
    app.state.loaded = loaded
    app.state.threshold = float(os.getenv("THRESHOLD", "0.5"))
    app.state.version = VersionResponse(
        api_version=read_api_version(),
        model_name=loaded.metadata.get("model_name", "phishing-email-clf"),
        model_version=os.getenv("MODEL_VERSION", "dev"),
        data_version=os.getenv("DATA_VERSION", "unknown"),
        git_sha=os.getenv("GIT_SHA", "unknown"),
    )
    logger.info(json.dumps({"event": "startup", "model_ready": loaded.ready, **app.state.version.model_dump()}))
    yield


app = FastAPI(
    title="Phishing Email Detector",
    description="Classifies email text as phishing or safe. The model is trained and versioned in Azure Machine Learning.",
    version=read_api_version(),
    lifespan=lifespan,
)


def score(request: Request, texts: list[str]) -> list[Prediction]:
    loaded: LoadedModel = request.app.state.loaded
    if not loaded.ready:
        raise HTTPException(status_code=503, detail="The model is not loaded")

    start = time.perf_counter()
    cleaned = [clean_text(text) for text in texts]
    probabilities = loaded.model.predict_proba(cleaned)[:, loaded.phishing_column]
    latency_ms = (time.perf_counter() - start) * 1000 / len(texts)

    threshold = request.app.state.threshold
    model_version = request.app.state.version.model_version
    predictions = []
    for probability in probabilities:
        label = "phishing" if probability >= threshold else "safe"
        prediction = Prediction(label=label, probability_phishing=round(float(probability), 6), model_version=model_version)
        predictions.append(prediction)
        logger.info(json.dumps({
            "event": "prediction",
            "label": prediction.label,
            "probability_phishing": prediction.probability_phishing,
            "model_version": model_version,
            "latency_ms": round(latency_ms, 3),
        }))
    return predictions


@app.post("/predict", response_model=Prediction, responses={503: {"description": "The model is not loaded"}})
def predict(body: PredictRequest, request: Request) -> Prediction:
    return score(request, [body.email_text])[0]


@app.post("/predict/batch", response_model=BatchPredictResponse, responses={503: {"description": "The model is not loaded"}})
def predict_batch(body: BatchPredictRequest, request: Request) -> BatchPredictResponse:
    return BatchPredictResponse(predictions=score(request, body.emails))


@app.get("/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
def health(request: Request):
    loaded: LoadedModel = request.app.state.loaded
    if loaded.ready:
        return HealthResponse(status="ok")
    return JSONResponse(status_code=503, content=HealthResponse(status="unavailable", detail=loaded.error).model_dump())


@app.get("/version", response_model=VersionResponse)
def version(request: Request) -> VersionResponse:
    return request.app.state.version
