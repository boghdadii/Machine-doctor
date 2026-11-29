import math
import os
import time
from collections import deque
import requests

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
GRAFANA_USER = os.getenv("GRAFANA_USER", "admin")
GRAFANA_PASS = os.getenv("GRAFANA_PASS", "admin")

POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "10"))
WINDOW_SIZE = int(os.getenv("WINDOW_SIZE", "15"))
Z_THRESHOLD = float(os.getenv("Z_THRESHOLD", "3.0"))

# Queries to watch (override via env vars if your metric names differ)
QUERIES = {
    "request_rate": os.getenv(
        "PROMQL_RPS",
        "sum(rate(machine_doctor_requests_total[1m]))",
    ),
    "p95_latency": os.getenv(
        "PROMQL_LATENCY",
        "histogram_quantile(0.95, sum(rate(machine_doctor_prediction_latency_seconds_bucket[1m])) by (le))",
    ),
}

history = {name: deque(maxlen=WINDOW_SIZE) for name in QUERIES}


def query_prometheus(expr: str) -> float | None:
    try:
        resp = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": expr},
            timeout=5,
        )
        data = resp.json().get("data", {}).get("result", [])
        if not data:
            return None
        val = float(data[0]["value"][1])
        return None if (math.isnan(val) or math.isinf(val)) else val
    except Exception as e:
        print(f"[ERROR] Prometheus query failed: {e}")
        return None


def post_grafana_annotation(metric: str, value: float, z_score: float):
    payload = {
        "text": f"AIOps Anomaly: {metric} = {value:.4f} (z={z_score:.2f}σ)",
        "tags": ["aiops", "anomaly", metric],
    }
    try:
        resp = requests.post(
            f"{GRAFANA_URL}/api/annotations",
            auth=(GRAFANA_USER, GRAFANA_PASS),
            json=payload,
            timeout=5,
        )
        print(f"[ALERT] Posted Grafana annotation ({resp.status_code}): {payload['text']}")
    except Exception as e:
        print(f"[ERROR] Grafana annotation failed: {e}")


def check_metric(name: str, expr: str):
    val = query_prometheus(expr)
    if val is None:
        return

    buf = history[name]
    if len(buf) >= 6:
        mean = sum(buf) / len(buf)
        std = math.sqrt(sum((x - mean) ** 2 for x in buf) / len(buf))
        if std > 1e-6:
            z = (val - mean) / std
            print(f"[INFO] {name}: val={val:.4f} | mean={mean:.4f} | std={std:.4f} | z={z:.2f}")
            if abs(z) > Z_THRESHOLD:
                post_grafana_annotation(name, val, z)
                return  # Don't pollute baseline with the anomaly itself
        else:
            print(f"[INFO] {name}: val={val:.4f} (building variance...)")
    else:
        print(f"[WARMUP] {name}: {len(buf)+1}/6 samples (val={val:.4f})")

    buf.append(val)


if __name__ == "__main__":
    print("Starting Machine Doctor AIOps Anomaly Detector...")
    while True:
        for metric_name, promql in QUERIES.items():
            check_metric(metric_name, promql)
        time.sleep(POLL_INTERVAL)