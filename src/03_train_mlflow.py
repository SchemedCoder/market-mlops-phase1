import argparse
import json
import os
from datetime import datetime, timezone

import duckdb
import mlflow
import mlflow.sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, roc_auc_score

DEFAULT_PROCESSED_PATH = os.getenv("PROCESSED_DATA_PATH", "data/processed/features.parquet")
DEFAULT_MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
DEFAULT_EXPERIMENT_NAME = os.getenv("MLFLOW_EXPERIMENT_NAME", "crypto-intraday-direction")
DEFAULT_MODEL_NAME = os.getenv("MLFLOW_MODEL_NAME", "Crypto_BTC_Direction_RF")
DEFAULT_RUN_NAME = os.getenv("MLFLOW_RUN_NAME", "rf-baseline-v1")
DEFAULT_METRICS_OUTPUT = os.getenv("METRICS_OUTPUT_PATH", "")

FEATURE_COLS = [
    "ret_1",
    "ret_3",
    "hl_range_pct",
    "body_pct",
    "sma_spread",
    "rolling_vol_1h",
]


def _escape_sql_path(path: str) -> str:
    return path.replace("\\", "/").replace("'", "''")


def train_and_log(
    processed_path: str = DEFAULT_PROCESSED_PATH,
    tracking_uri: str = DEFAULT_MLFLOW_TRACKING_URI,
    experiment_name: str = DEFAULT_EXPERIMENT_NAME,
    model_name: str | None = DEFAULT_MODEL_NAME,
    run_name: str = DEFAULT_RUN_NAME,
    metrics_output_path: str | None = DEFAULT_METRICS_OUTPUT or None,
) -> dict:
    # 1. Load processed features via DuckDB
    safe_path = _escape_sql_path(processed_path)
    con = duckdb.connect()
    try:
        df = con.execute(f"SELECT * FROM read_parquet('{safe_path}')").df()
    finally:
        con.close()

    if len(df) < 10:
        raise ValueError(f"Not enough rows to train and evaluate: got {len(df)} rows.")

    # 2. Strict chronological split (never random-shuffle time series)
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[FEATURE_COLS], train_df["target_up"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["target_up"]

    # 3. Connect to MLflow (PostgreSQL backend in dev/CI)
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    params = {
        "n_estimators": int(os.getenv("RF_N_ESTIMATORS", "150")),
        "max_depth": int(os.getenv("RF_MAX_DEPTH", "6")),
        "min_samples_leaf": int(os.getenv("RF_MIN_SAMPLES_LEAF", "10")),
        "random_state": int(os.getenv("RF_RANDOM_STATE", "42")),
    }

    with mlflow.start_run(run_name=run_name) as run:
        model = RandomForestClassifier(**params)
        model.fit(X_train, y_train)

        preds = model.predict(X_test)
        probs = model.predict_proba(X_test)[:, 1] if len(model.classes_) == 2 else preds

        metrics = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "train_rows": len(train_df),
            "test_rows": len(test_df),
        }
        if y_test.nunique() == 2 and len(model.classes_) == 2:
            metrics["roc_auc"] = round(float(roc_auc_score(y_test, probs)), 4)

        ticker = str(df["ticker"].iloc[0]) if "ticker" in df.columns else "unknown"
        mlflow.log_params(params)
        mlflow.log_param("ticker", ticker)
        mlflow.log_metrics(metrics)

        log_kwargs = {
            "sk_model": model,
            "name": "intraday_rf_model",
            "skops_trusted_types": ["sklearn.tree._tree.Tree"],
        }
        if model_name:
            log_kwargs["registered_model_name"] = model_name
        mlflow.sklearn.log_model(**log_kwargs)

        summary = {
            "run_id": run.info.run_id,
            "experiment_name": experiment_name,
            "model_name": model_name,
            "ticker": ticker,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "metrics": metrics,
            "params": params,
        }

        if metrics_output_path:
            os.makedirs(os.path.dirname(metrics_output_path) or ".", exist_ok=True)
            with open(metrics_output_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2)

        print("Training complete. Logged to MLflow:")
        print(json.dumps(summary, indent=2))
        return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train RandomForest direction classifier and log/register to MLflow."
    )
    parser.add_argument("--input", default=DEFAULT_PROCESSED_PATH, help="Features Parquet path")
    parser.add_argument("--tracking-uri", default=DEFAULT_MLFLOW_TRACKING_URI)
    parser.add_argument("--experiment-name", default=DEFAULT_EXPERIMENT_NAME)
    parser.add_argument("--model-name", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--run-name", default=DEFAULT_RUN_NAME)
    parser.add_argument(
        "--no-register",
        action="store_true",
        help="Skip registering the model in the MLflow Model Registry.",
    )
    parser.add_argument(
        "--metrics-output",
        default=DEFAULT_METRICS_OUTPUT or None,
        help="Optional JSON file path to save run metrics for CI/automations.",
    )
    args = parser.parse_args()

    train_and_log(
        processed_path=args.input,
        tracking_uri=args.tracking_uri,
        experiment_name=args.experiment_name,
        model_name=None if args.no_register else args.model_name,
        run_name=args.run_name,
        metrics_output_path=args.metrics_output,
    )


if __name__ == "__main__":
    main()
