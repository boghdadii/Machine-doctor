import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from ucimlrepo import fetch_ucirepo
from xgboost import XGBClassifier

RANDOM_STATE = 42
MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)


def load_data() -> tuple[pd.DataFrame, pd.Series]:
    """Fetch AI4I 2020 dataset from UCI ML Repository and drop leaky/ID columns."""
    dataset = fetch_ucirepo(id=601)
    df = dataset.data.original.copy()

    # Target column
    y = df["Machine failure"].astype(int)

    # Drop IDs, target, and failure-subtype columns (data leakage)
    drop_cols = [
        "UDI",
        "Product ID",
        "Machine failure",
        "TWF",
        "HDF",
        "PWF",
        "OSF",
        "RNF",
    ]
    X = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # Clean column names so they map cleanly to JSON fields in FastAPI later
    X = X.rename(
        columns={
            "Type": "machine_type",
            "Air temperature": "air_temperature",
            "Process temperature": "process_temperature",
            "Rotational speed": "rotational_speed",
            "Torque": "torque",
            "Tool wear": "tool_wear",
        }
    )
    return X, y


def build_preprocessor() -> ColumnTransformer:
    categorical_features = ["machine_type"]
    numeric_features = [
        "air_temperature",
        "process_temperature",
        "rotational_speed",
        "torque",
        "tool_wear",
    ]

    return ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_features,
            ),
            ("num", "passthrough", numeric_features),
        ]
    )


def evaluate_model(name: str, model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    metrics = {
        "model": name,
        "precision": round(float(precision_score(y_test, y_pred)), 4),
        "recall": round(float(recall_score(y_test, y_pred)), 4),
        "f1": round(float(f1_score(y_test, y_pred)), 4),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
    }

    print(f"\n=== {name} ===")
    print(classification_report(y_test, y_pred, digits=4))
    print(f"PR-AUC: {metrics['pr_auc']}")
    return metrics


def main() -> None:
    print("Loading AI4I 2020 dataset...")
    X, y = load_data()
    print(f"Dataset shape: {X.shape} | Failure rate: {y.mean():.2%}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE
    )

    # Imbalance ratio for XGBoost's scale_pos_weight
    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = neg_count / pos_count

    candidates = {
        "random_forest": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=300,
                        class_weight="balanced",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "xgboost": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "classifier",
                    XGBClassifier(
                        n_estimators=300,
                        max_depth=5,
                        learning_rate=0.05,
                        scale_pos_weight=scale_pos_weight,
                        eval_metric="logloss",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }

    results = []
    trained_models = {}

    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        metrics = evaluate_model(name, pipeline, X_test, y_test)
        results.append(metrics)
        trained_models[name] = pipeline

    # Pick winner by F1 score
    winner_metrics = max(results, key=lambda r: r["f1"])
    winner_name = winner_metrics["model"]
    winner_model = trained_models[winner_name]

    model_path = MODELS_DIR / "model.joblib"
    metrics_path = MODELS_DIR / "metrics.json"

    joblib.dump(winner_model, model_path)
    metrics_path.write_text(json.dumps({"winner": winner_metrics, "all": results}, indent=2))

    print(f"\nWinner: {winner_name} (F1 = {winner_metrics['f1']})")
    print(f"Saved model to {model_path}")
    print(f"Saved metrics to {metrics_path}")


if __name__ == "__main__":
    main()