# Market MLOps Phase 1 — 24/7 Crypto Edition (`crypto-24x7`)

End-to-end **Project 1** of the Real-Time Market MLOps stack, configured for **24/7 cryptocurrency data** (`BTC-USD` default; also supports `ETH-USD`, `SOL-USD`, or stock tickers like `^NSEI`):
- **DuckDB 2.0+** for zero-server SQL feature engineering over Parquet candles
- **PostgreSQL 16 (`pgvector/pgvector:pg16`)** as the MLflow tracking & model registry backend (and ready for Phase 2/3 vector search)
- **MLflow 3.18+** for experiment tracking, metrics logging, and model registration (`Crypto_BTC_Direction_RF`)
- **GitHub Actions** pre-configured for automated CI and **24/7 scheduled/manual retraining**

> **Branch note:** The `main` branch holds the Nifty 50 (`^NSEI`) edition. This `crypto-24x7` branch switches all defaults and schedules to 24/7 crypto (`BTC-USD`) so you can test live data anytime from your phone.

## Project Structure

```text
market-mlops-phase1/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                 # Lint (ruff), unit tests (pytest), Docker Compose check
│   │   └── retrain-pipeline.yml   # 24/7 scheduled (every 6h) & manual crypto retrain
│   └── dependabot.yml             # Weekly pip & Actions dependency updates
├── docker-compose.yml             # PostgreSQL 16 (with pgvector ready)
├── requirements.txt               # Core runtime stack
├── requirements-dev.txt           # Testing & linting tools
├── Makefile                       # One-line shortcuts
├── .env.example                   # Config overrides for local & automation runs
├── data/
│   ├── raw/                       # Raw 5m Parquet candles (gitignored)
│   └── processed/                 # DuckDB-engineered ML features & metrics (gitignored)
├── src/
│   ├── 01_ingest_market.py        # Fetches 60d of 5m crypto candles via yfinance -> Parquet
│   ├── 02_duckdb_features.py      # SQL feature engineering inside DuckDB
│   ├── 03_train_mlflow.py         # Chronological split, RF training, MLflow + Postgres logging
│   └── run_pipeline.py            # Runs all 3 steps sequentially (for cron / CI / automations)
└── tests/
    └── test_pipeline.py           # Offline unit tests with synthetic BTC-USD OHLCV data
```

## Quick Start (Local)

1. **Start PostgreSQL (Docker):**
   ```bash
   docker compose up -d
   ```

2. **Create virtual environment & install dependencies (Python 3.11+):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements-dev.txt
   ```

3. **Start the MLflow server backed by PostgreSQL (keep running):**
   ```bash
   mlflow server \
     --backend-store-uri postgresql+psycopg2://mlops_user:mlops_password@localhost:5432/mlflow_db \
     --default-artifact-root ./mlartifacts \
     --host 127.0.0.1 --port 5000
   ```

4. **Run the pipeline (in a second terminal with `.venv` active):**
   ```bash
   python src/run_pipeline.py --ticker BTC-USD
   ```
   Or swap to another coin anytime:
   ```bash
   python src/run_pipeline.py --ticker ETH-USD
   ```

Open `http://127.0.0.1:5000` to inspect runs, metrics, and the registered model `Crypto_BTC_Direction_RF`.

## Automations Ready (24/7 Crypto)

### 1. Continuous Integration (`.github/workflows/ci.yml`)
Runs automatically on every push/PR to `main`:
- Lints `src/` and `tests/` with **Ruff**
- Validates `docker-compose.yml`
- Runs offline unit tests with **pytest**

### 2. Scheduled & Manual Retraining (`.github/workflows/retrain-pipeline.yml`)
- **Schedule:** Every 6 hours, 24/7 (`0 */6 * * *`) — *note: GitHub Actions cron schedules only run automatically after a branch is merged into `main`.*
- **Manual trigger (`workflow_dispatch`):** Run right now from your phone in the **Actions** tab → select **Use workflow from: `crypto-24x7`** → pick `ticker` (`BTC-USD`, `ETH-USD`, `SOL-USD`, or `^NSEI`), `period`, and `interval`.
- Spins up a clean `pgvector/pgvector:pg16` service container + MLflow tracking server
- Runs `src/run_pipeline.py`, publishes a Markdown metrics table to the GitHub Job Summary, and uploads `metrics.json`, `features.parquet`, and `mlartifacts/` as workflow artifacts (14-day retention)

### 3. Configuration via Environment Variables
See [`.env.example`](.env.example) for all supported overrides (`MARKET_TICKER`, `MARKET_PERIOD`, `MARKET_INTERVAL`, `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME`, `RF_*` hyperparameters, and `METRICS_OUTPUT_PATH`).

## Next Phase Roadmap
- **Phase 2:** Real-time feature serving & inference API (**Redis** + **FastAPI**) on top of `Crypto_BTC_Direction_RF`
- **Phase 3:** Crypto news RAG (**Qdrant** or **pgvector**) for alert explanations
