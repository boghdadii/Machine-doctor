from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "machine_doctor_requests_total",
    "Total HTTP requests",
    ["endpoint", "status"],
)

PREDICTION_LATENCY = Histogram(
    "machine_doctor_prediction_latency_seconds",
    "Time spent running model inference",
)

PREDICTIONS_BY_CLASS = Counter(
    "machine_doctor_predictions_total",
    "Total predictions by predicted class",
    ["predicted_class"],
)
