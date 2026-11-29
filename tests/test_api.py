from fastapi.testclient import TestClient
from app.main import app


def test_health():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "model_loaded": True}


def test_predict_valid():
    payload = {
        "machine_type": "M",
        "air_temperature": 298.1,
        "process_temperature": 308.6,
        "rotational_speed": 1551.0,
        "torque": 42.8,
        "tool_wear": 10.0,
    }
    with TestClient(app) as client:
        res = client.post("/predict", json=payload)
        assert res.status_code == 200
        body = res.json()
        assert body["failure_prediction"] in (0, 1)
        assert 0.0 <= body["failure_probability"] <= 1.0
        assert body["risk_level"] in ("low", "medium", "high")


def test_predict_invalid_input():
    bad_payload = {
        "machine_type": "Z",
        "air_temperature": -50.0,
        "process_temperature": 308.6,
        "rotational_speed": 1551.0,
        "torque": 42.8,
        "tool_wear": 10.0,
    }
    with TestClient(app) as client:
        res = client.post("/predict", json=bad_payload)
        assert res.status_code == 422


def test_metrics():
    with TestClient(app) as client:
        res = client.get("/metrics")
        assert res.status_code == 200
        assert "machine_doctor_requests_total" in res.text
