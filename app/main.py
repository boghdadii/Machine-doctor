import time
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.metrics import PREDICTIONS_BY_CLASS, PREDICTION_LATENCY, REQUEST_COUNT
from app.schemas import PredictionResponse, SensorReading

MODEL_PATH = Path("models/model.joblib")
model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    if not MODEL_PATH.exists():
        raise RuntimeError(f"Model file not found at {MODEL_PATH}. Run training/train.py first.")
    model = joblib.load(MODEL_PATH)
    yield


app = FastAPI(title="Machine Doctor API", version="1.0.0", lifespan=lifespan)


@app.get("/health")
def health():
    REQUEST_COUNT.labels(endpoint="/health", status="200").inc()
    return {"status": "ok", "model_loaded": model is not None}


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict", response_model=PredictionResponse)
def predict(reading: SensorReading):
    if model is None:
        REQUEST_COUNT.labels(endpoint="/predict", status="503").inc()
        raise HTTPException(status_code=503, detail="Model not loaded")

    start = time.perf_counter()
    features = pd.DataFrame([reading.model_dump()])
    prob = float(model.predict_proba(features)[0][1])
    pred = int(prob >= 0.5)
    PREDICTION_LATENCY.observe(time.perf_counter() - start)

    risk = "high" if prob >= 0.7 else "medium" if prob >= 0.3 else "low"
    PREDICTIONS_BY_CLASS.labels(predicted_class=str(pred)).inc()
    REQUEST_COUNT.labels(endpoint="/predict", status="200").inc()

    return PredictionResponse(
        failure_prediction=pred,
        failure_probability=round(prob, 4),
        risk_level=risk,
    )
