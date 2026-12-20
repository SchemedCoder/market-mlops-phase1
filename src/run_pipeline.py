import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"


def run_step(script_name: str, args: list[str] | None = None) -> None:
    script_path = SRC_DIR / script_name
    cmd = [sys.executable, str(script_path), *(args or [])]
    print(f"\n==> Running: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the full Phase 1 offline MLOps pipeline end-to-end."
    )
    parser.add_argument("--ticker", default=os.getenv("MARKET_TICKER", "BTC-USD"))
    parser.add_argument("--period", default=os.getenv("MARKET_PERIOD", "60d"))
    parser.add_argument("--interval", default=os.getenv("MARKET_INTERVAL", "5m"))
    parser.add_argument(
        "--skip-ingest",
        action="store_true",
        help="Reuse existing raw Parquet file instead of downloading from yfinance.",
    )
    parser.add_argument(
        "--metrics-output",
        default=os.getenv("METRICS_OUTPUT_PATH", "data/processed/metrics.json"),
    )
    args = parser.parse_args()

    if not args.skip_ingest:
        run_step(
            "01_ingest_market.py",
            ["--ticker", args.ticker, "--period", args.period, "--interval", args.interval],
        )
    run_step("02_duckdb_features.py")
    run_step("03_train_mlflow.py", ["--metrics-output", args.metrics_output])
    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
