import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SRC_DIR / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_synthetic_ohlcv(path: Path, n_rows: int = 120) -> Path:
    rng = np.random.default_rng(42)
    timestamps = pd.date_range("2026-10-01 00:00:00", periods=n_rows, freq="5min", tz="UTC")
    closes = 95000.0 + np.cumsum(rng.normal(0, 120, size=n_rows))
    opens = np.roll(closes, 1)
    opens[0] = closes[0] - 50.0
    highs = np.maximum(opens, closes) + rng.uniform(10, 80, size=n_rows)
    lows = np.minimum(opens, closes) - rng.uniform(10, 80, size=n_rows)
    volumes = rng.integers(1000, 50000, size=n_rows)

    df = pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
            "ticker": "BTC-USD",
        }
    )
    df.to_parquet(path, index=False)
    return path


def test_duckdb_features_output_schema_and_no_nulls(tmp_path: Path):
    raw_path = _make_synthetic_ohlcv(tmp_path / "raw.parquet", n_rows=120)
    processed_path = tmp_path / "features.parquet"

    features_mod = _load_module("duckdb_features", "02_duckdb_features.py")
    row_count = features_mod.build_features(str(raw_path), str(processed_path))

    assert processed_path.exists()
    assert row_count == 120 - 3 - 1  # 3 warm-up rows for LAG(3) + 1 trailing row without next_close

    df = pd.read_parquet(processed_path)
    expected_cols = [
        "timestamp",
        "ticker",
        "close",
        "ret_1",
        "ret_3",
        "hl_range_pct",
        "body_pct",
        "sma_spread",
        "rolling_vol_1h",
        "target_up",
    ]
    assert list(df.columns) == expected_cols
    assert not df.isna().any().any()
    assert set(df["target_up"].unique()).issubset({0, 1})
    assert df["timestamp"].is_monotonic_increasing


def test_train_mlflow_logs_metrics_and_writes_json(tmp_path: Path):
    raw_path = _make_synthetic_ohlcv(tmp_path / "raw.parquet", n_rows=150)
    processed_path = tmp_path / "features.parquet"
    metrics_path = tmp_path / "metrics.json"
    db_path = tmp_path / "mlflow_test.db"

    features_mod = _load_module("duckdb_features", "02_duckdb_features.py")
    features_mod.build_features(str(raw_path), str(processed_path))

    train_mod = _load_module("train_mlflow", "03_train_mlflow.py")
    summary = train_mod.train_and_log(
        processed_path=str(processed_path),
        tracking_uri=f"sqlite:///{db_path}",
        experiment_name="test-crypto-direction",
        model_name="Test_Crypto_BTC_RF",
        run_name="pytest-run",
        metrics_output_path=str(metrics_path),
    )

    assert metrics_path.exists()
    saved = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert saved["run_id"] == summary["run_id"]
    assert 0.0 <= saved["metrics"]["accuracy"] <= 1.0
    assert saved["metrics"]["train_rows"] > saved["metrics"]["test_rows"]
    assert saved["ticker"] == "BTC-USD"
