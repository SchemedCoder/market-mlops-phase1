<div align="center">

# Market MLOps — Phase 1

**End-to-end intraday market direction pipeline with DuckDB 2.0, PostgreSQL (`pgvector`), MLflow 3.18, and GitHub Actions automation.**

*Defaults to **Nifty 50 equities (`^NSEI`)** on `main` — or switch seamlessly to **24/7 Cryptocurrency (`BTC-USD`)** via env vars, CLI flags, or the [`crypto-24x7`](https://github.com/SchemedCoder/market-mlops-phase1/tree/crypto-24x7) branch.*

<p>
  <a href="https://github.com/SchemedCoder/market-mlops-phase1/actions/workflows/ci.yml">
    <img alt="CI" src="https://github.com/SchemedCoder/market-mlops-phase1/actions/workflows/ci.yml/badge.svg" />
  </a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" />
  <img alt="DuckDB 2.0+" src="https://img.shields.io/badge/DuckDB-2.0%2B-FFF000?logo=duckdb&logoColor=black" />
  <img alt="PostgreSQL 16 + pgvector" src="https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white" />
  <img alt="MLflow 3.18+" src="https://img.shields.io/badge/MLflow-3.18%2B-0194E2?logo=mlflow&logoColor=white" />
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.5%2B-F7931E?logo=scikitlearn&logoColor=white" />
</p>

<p>
  <a href="https://github.com/SchemedCoder/market-mlops-phase1/actions/workflows/retrain-pipeline.yml"><strong>▶ Run Live Retrain</strong></a>
  &nbsp;·&nbsp;
  <a href="https://codespaces.new/SchemedCoder/market-mlops-phase1?quickstart=1"><strong>☁ Open in Codespaces</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/SchemedCoder/market-mlops-phase1/pull/9"><strong>⇄ Crypto 24/7 (PR #9)</strong></a>
  &nbsp;·&nbsp;
  <a href="#roadmap"><strong>🗺 Roadmap</strong></a>
</p>

---

[Architecture](#architecture) · [Editions](#two-editions-one-repo) · [Live Snapshot](#sample-live-run-snapshot) · [Quick Start](#quick-start) · [Features](#feature-engineering-duckdb) · [Automations](#automations--cicd) · [Configuration](#configuration--cli-reference) · [Design Decisions](#key-engineering-decisions)

</div>

> [!TIP]
> **Testing on weekends or 24/7 from your phone?** Run the [**Automated Market Retrain Pipeline**](https://github.com/SchemedCoder/market-mlops-phase1/actions/workflows/retrain-pipeline.yml) with `ticker=BTC-USD` (or check out the **`crypto-24x7`** branch in [PR #9](https://github.com/SchemedCoder/market-mlops-phase1/pull/9)).

---

## 🏗 Architecture

The pipeline separates **ingestion**, **zero-server SQL feature engineering**, and **model tracking/registration** so every step runs identically on a laptop, inside GitHub Codespaces, or inside a scheduled GitHub Actions runner.

```mermaid
flowchart LR
    A["yfinance API<br/>(5m OHLCV candles)"] --> B["01_ingest_market.py<br/>data/raw/market_5m.parquet"]
    B --> C["02_duckdb_features.py<br/>DuckDB 2.0 Window SQL"]
    C --> D["data/processed/features.parquet<br/>(6 features + target_up)"]
    D --> E["03_train_mlflow.py<br/>Chronological 80/20 Split + RF"]
    E --> F["MLflow Tracking Server<br/>(skops artifact store)"]
    F --> G[("PostgreSQL 16<br/>pgvector/pgvector:pg16")]
    E --> H["metrics.json<br/>(Job Summary + Artifacts)"]

    subgraph GHA["GitHub Actions Automation"]
        T["Cron Schedule / Manual Trigger<br/>(workflow_dispatch)"] -.-> A
    end
```

---

## 🔀 Two Editions, One Repo

Click either card below to compare defaults, schedules, and triggers.

<details open>
<summary><strong>📈 Nifty 50 Edition — <code>main</code> branch (Current Default)</strong></summary>

| Setting | Value |
| :--- | :--- |
| **Default Ticker** | `^NSEI` (also works with `RELIANCE.NS`, `TCS.NS`, `BTC-USD`, etc.) |
| **Market Hours** | NSE market weekdays |
| **MLflow Experiment** | `nifty50-intraday-direction` |
| **Registered Model** | `Nifty50_Direction_RF` |
| **Cron Schedule** | Weekdays at `10:30 UTC` / `16:00 IST` (`30 10 * * 1-5`) |
| **Workflow** | [`.github/workflows/retrain-pipeline.yml`](.github/workflows/retrain-pipeline.yml) |

</details>

<details>
<summary><strong>🪙 Crypto 24/7 Edition — <code>crypto-24x7</code> branch (<a href="https://github.com/SchemedCoder/market-mlops-phase1/pull/9">PR #9</a>)</strong></summary>

| Setting | Value |
| :--- | :--- |
| **Default Ticker** | `BTC-USD` (also works with `ETH-USD`, `SOL-USD`, etc.) |
| **Market Hours** | 24/7 — runs weekends and holidays |
| **MLflow Experiment** | `crypto-intraday-direction` |
| **Registered Model** | `Crypto_BTC_Direction_RF` |
| **Cron Schedule** | Every 6 hours (`0 */6 * * *`)* |
| **Branch / PR** | [`crypto-24x7`](https://github.com/SchemedCoder/market-mlops-phase1/tree/crypto-24x7) · [PR #9](https://github.com/SchemedCoder/market-mlops-phase1/pull/9) |

*\*Note: GitHub Actions `cron` schedules only auto-fire after a branch is merged into `main`. Manual runs via **Run workflow** work right now on `crypto-24x7`.*

</details>

---

## 📊 Sample Live Run Snapshot

Verified output from running this exact pipeline on 24/7 crypto feeds (`14d × 5m`, `3,914` raw candles → `3,910` DuckDB feature rows, `3,128` train / `782` chronological holdout test rows) on **`2026-12-20 14:05 UTC`**:

| Asset | Last Close | 24h Move | Signal | P(Up) | Holdout Acc | Precision | ROC AUC |
| :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: |
| **BTC-USD** | \$46,490.43 | -1.56% | **▲ UP** | 60.3% | 52.6% | 51.3% | 0.545 |
| **ETH-USD** | \$1,539.04 | -1.44% | **▲ UP** | 52.4% | 50.9% | 50.5% | 0.529 |
| **SOL-USD** | \$60.28 | +0.05% | **▼ DOWN** | 32.5% | 54.3% | 53.3% | 0.545 |

> [!NOTE]
> These metrics are an honest baseline from 6 simple price-action features and a default `RandomForestClassifier` — built to verify the end-to-end MLOps pipeline rather than claim trading edge.

---

## 🚀 Quick Start

Choose how you want to run the project:

<details open>
<summary><strong>📱 Option 1: Run from Mobile / iPhone (Zero Setup)</strong></summary>

1. Open [**Automated Market Retrain Pipeline**](https://github.com/SchemedCoder/market-mlops-phase1/actions/workflows/retrain-pipeline.yml) in Safari or the GitHub mobile app.
2. Tap **Run workflow**.
3. Keep `main` with `^NSEI` (or pick **`crypto-24x7`** / type `BTC-USD`, `ETH-USD`, `SOL-USD` for 24/7 data), set `period` (`60d`) and `interval` (`5m`), then tap **Run workflow**.
4. After ~1–2 minutes, inspect the **Retrain Summary** table directly on the run page and download the `metrics.json`, `features.parquet`, `mlartifacts/`, and `mlflow.log` artifacts.

Or trigger it from any terminal with the GitHub CLI:

```bash
# Nifty 50 (default on main)
gh workflow run retrain-pipeline.yml \
  -R SchemedCoder/market-mlops-phase1 \
  -f ticker=^NSEI -f period=60d -f interval=5m

# 24/7 Crypto override (no branch switch required)
gh workflow run retrain-pipeline.yml \
  -R SchemedCoder/market-mlops-phase1 \
  -f ticker=BTC-USD -f period=60d -f interval=5m
```

</details>

<details>
<summary><strong>☁ Option 2: Interactive Browser IDE + MLflow UI (GitHub Codespaces)</strong></summary>

Launch a ready-to-use Linux + Python + Docker workspace right in your browser (works on desktop and mobile Safari):

**[→ Launch Codespace on `main`](https://codespaces.new/SchemedCoder/market-mlops-phase1?quickstart=1)**

Then run:

```bash
make install
make up
make mlflow    # Forward port 5000 in the Ports tab to open the MLflow UI
```

In a second terminal:

```bash
make pipeline
```

</details>

<details>
<summary><strong>💻 Option 3: Local Machine (Docker + Python 3.11+)</strong></summary>

#### Using `Makefile` shortcuts

```bash
make install   # Creates .venv and installs requirements-dev.txt
make up        # Starts pgvector/pgvector:pg16 on port 5432
make mlflow    # Terminal 1: starts MLflow tracking server on http://127.0.0.1:5000
make pipeline  # Terminal 2: runs ingest -> DuckDB features -> MLflow train
```

#### Step-by-step commands (Mac / Linux / Windows)

```bash
# 1. Start PostgreSQL 16 (with pgvector ready for future phases)
docker compose up -d

# 2. Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 3. Start MLflow server backed by PostgreSQL (keep running)
mlflow server \
  --backend-store-uri postgresql+psycopg2://mlops_user:mlops_password@localhost:5432/mlflow_db \
  --default-artifact-root ./mlartifacts \
  --host 127.0.0.1 --port 5000

# 4. Run the pipeline in a second terminal (with .venv active)
python src/run_pipeline.py --ticker ^NSEI
```

Run individual stages or swap tickers anytime:

```bash
python src/01_ingest_market.py --ticker BTC-USD --period 30d --interval 5m
python src/02_duckdb_features.py
python src/03_train_mlflow.py --metrics-output data/processed/metrics.json
```

Open `http://127.0.0.1:5000` to inspect runs, hyperparameters, metrics, and the registered model **`Nifty50_Direction_RF`**.

#### Local checks

```bash
make lint   # ruff check src tests
make test   # pytest (offline synthetic OHLCV tests — no internet needed)
make down   # stops PostgreSQL container
```

</details>

---

## 🧮 Feature Engineering (DuckDB)

[`src/02_duckdb_features.py`](src/02_duckdb_features.py) executes vectorized window SQL directly against raw Parquet with zero database server required:

| Column | Role | Definition |
| :--- | :--- | :--- |
| `ret_1` | Feature | 1-bar return: `(close - LAG(close, 1)) / LAG(close, 1)` |
| `ret_3` | Feature | 3-bar (15m) return: `(close - LAG(close, 3)) / LAG(close, 3)` |
| `hl_range_pct` | Feature | Intraday candle range: `(high - low) / open` |
| `body_pct` | Feature | Candle body momentum: `(close - open) / open` |
| `sma_spread` | Feature | Short vs. medium trend: `(sma_5 - sma_20) / sma_20` |
| `rolling_vol_1h` | Feature | 12-bar (1h) sample stddev of `ret_1` |
| `target_up` | Target | `1` if next 5m `close > close`, else `0` (trailing `NULL` bar excluded) |

<details>
<summary><strong>Inspect the exact DuckDB SQL pipeline</strong></summary>

```sql
WITH base AS (
    SELECT
        timestamp, ticker, open, high, low, close, volume,
        (close - LAG(close, 1) OVER (ORDER BY timestamp))
            / NULLIF(LAG(close, 1) OVER (ORDER BY timestamp), 0) AS ret_1,
        (close - LAG(close, 3) OVER (ORDER BY timestamp))
            / NULLIF(LAG(close, 3) OVER (ORDER BY timestamp), 0) AS ret_3,
        (high - low) / NULLIF(open, 0) AS hl_range_pct,
        (close - open) / NULLIF(open, 0) AS body_pct,
        AVG(close) OVER (ORDER BY timestamp ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) AS sma_5,
        AVG(close) OVER (ORDER BY timestamp ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS sma_20,
        LEAD(close, 1) OVER (ORDER BY timestamp) AS next_close
    FROM read_parquet('data/raw/market_5m.parquet')
),
features AS (
    SELECT
        timestamp, ticker, close, ret_1, ret_3, hl_range_pct, body_pct,
        (sma_5 - sma_20) / NULLIF(sma_20, 0) AS sma_spread,
        STDDEV_SAMP(ret_1) OVER (
            ORDER BY timestamp ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS rolling_vol_1h,
        next_close,
        CASE WHEN next_close > close THEN 1 ELSE 0 END AS target_up
    FROM base
)
SELECT
    timestamp, ticker, close, ret_1, ret_3, hl_range_pct,
    body_pct, sma_spread, rolling_vol_1h, target_up
FROM features
WHERE ret_1 IS NOT NULL
  AND ret_3 IS NOT NULL
  AND rolling_vol_1h IS NOT NULL
  AND sma_spread IS NOT NULL
  AND next_close IS NOT NULL
ORDER BY timestamp;
```

</details>

---

## 🤖 Automations & CI/CD

| Workflow | Trigger | What It Does |
| :--- | :--- | :--- |
| [**CI**](.github/workflows/ci.yml) | Push / PR to `main` | Runs `ruff check src tests`, `docker compose config --quiet`, and offline `pytest` |
| [**Automated Market Retrain**](.github/workflows/retrain-pipeline.yml) | Weekdays `10:30 UTC` (`16:00 IST`) + manual `workflow_dispatch` | Boots `pgvector/pgvector:pg16` + MLflow server, executes `src/run_pipeline.py`, posts a Markdown summary table, and uploads `metrics.json`, `features.parquet`, `mlartifacts/`, and `mlflow.log` (14-day retention) |
| [**Dependabot**](.github/dependabot.yml) | Weekly | Checks for updates across `pip` and `github-actions` ([view open PRs](https://github.com/SchemedCoder/market-mlops-phase1/pulls)) |

---

## ⚙ Configuration & CLI Reference

Copy [`.env.example`](.env.example) to `.env` to override defaults for local or automated runs.

<details>
<summary><strong>Environment variables &amp; hyperparameters</strong></summary>

| Variable | Default (`main`) | Used By |
| :--- | :--- | :--- |
| `POSTGRES_USER` | `mlops_user` | `docker-compose.yml`, `Makefile` |
| `POSTGRES_PASSWORD` | `mlops_password` | `docker-compose.yml`, `Makefile` |
| `POSTGRES_DB` | `mlflow_db` | `docker-compose.yml`, `Makefile` |
| `POSTGRES_PORT` | `5432` | `docker-compose.yml`, `Makefile` |
| `MARKET_TICKER` | `^NSEI` | `01_ingest_market.py`, `run_pipeline.py` |
| `MARKET_PERIOD` | `60d` | `01_ingest_market.py`, `run_pipeline.py` |
| `MARKET_INTERVAL` | `5m` | `01_ingest_market.py`, `run_pipeline.py` |
| `RAW_DATA_PATH` | `data/raw/market_5m.parquet` | `01_ingest_market.py`, `02_duckdb_features.py` |
| `PROCESSED_DATA_PATH` | `data/processed/features.parquet` | `02_duckdb_features.py`, `03_train_mlflow.py` |
| `MLFLOW_TRACKING_URI` | `http://127.0.0.1:5000` | `03_train_mlflow.py` |
| `MLFLOW_EXPERIMENT_NAME` | `nifty50-intraday-direction` | `03_train_mlflow.py` |
| `MLFLOW_MODEL_NAME` | `Nifty50_Direction_RF` | `03_train_mlflow.py` |
| `MLFLOW_RUN_NAME` | `rf-baseline-v1` | `03_train_mlflow.py` |
| `METRICS_OUTPUT_PATH` | `""` (`data/processed/metrics.json` in orchestrator) | `03_train_mlflow.py`, `run_pipeline.py` |
| `RF_N_ESTIMATORS` | `150` | `03_train_mlflow.py` |
| `RF_MAX_DEPTH` | `6` | `03_train_mlflow.py` |
| `RF_MIN_SAMPLES_LEAF` | `10` | `03_train_mlflow.py` |
| `RF_RANDOM_STATE` | `42` | `03_train_mlflow.py` |

</details>

<details>
<summary><strong>CLI flags by script</strong></summary>

| Script | Flags |
| :--- | :--- |
| [`src/01_ingest_market.py`](src/01_ingest_market.py) | `--ticker`, `--period`, `--interval`, `--output` |
| [`src/02_duckdb_features.py`](src/02_duckdb_features.py) | `--input`, `--output` |
| [`src/03_train_mlflow.py`](src/03_train_mlflow.py) | `--input`, `--tracking-uri`, `--experiment-name`, `--model-name`, `--run-name`, `--no-register`, `--metrics-output` |
| [`src/run_pipeline.py`](src/run_pipeline.py) | `--ticker`, `--period`, `--interval`, `--skip-ingest`, `--metrics-output` |

</details>

<details>
<summary><strong>Project directory structure</strong></summary>

```text
market-mlops-phase1/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                 # Ruff lint, Docker Compose check & pytest
│   │   └── retrain-pipeline.yml   # Scheduled & manual retrain pipeline
│   └── dependabot.yml             # Weekly pip & GitHub Actions updates
├── data/
│   ├── raw/                       # Raw 5m Parquet candles (gitignored)
│   └── processed/                 # Features Parquet & metrics.json (gitignored)
├── src/
│   ├── 01_ingest_market.py        # yfinance -> Parquet
│   ├── 02_duckdb_features.py      # DuckDB 2.0 SQL feature engineering
│   ├── 03_train_mlflow.py         # Chronological split + RF + MLflow/Postgres
│   └── run_pipeline.py            # End-to-end orchestrator
├── tests/
│   └── test_pipeline.py           # Offline synthetic OHLCV unit tests
├── docker-compose.yml             # pgvector/pgvector:pg16 with health check
├── Makefile                       # Local shortcuts (install, up, mlflow, pipeline, test, lint)
├── pyproject.toml                 # Ruff & pytest settings
├── requirements.txt               # Core runtime dependencies
├── requirements-dev.txt           # Runtime + pytest & ruff
└── .env.example                   # Documented env overrides
```

</details>

---

## 🧠 Key Engineering Decisions

<details>
<summary><strong>Click to expand rationale &amp; real bugs caught</strong></summary>

- **No future data leakage (`next_close IS NOT NULL`):** Filtering out the trailing candle prevents labeling an incomplete final bar as `target_up = 0` when `LEAD(close, 1)` returns `NULL`.
- **Chronological 80/20 split:** Time-series candles are never randomly shuffled before splitting, avoiding look-ahead bias during validation.
- **MLflow 3.18.2 `skops` compatibility:** MLflow 3.18+ defaults to `skops` serialization, which blocks `RandomForestClassifier` unless `skops_trusted_types=["sklearn.tree._tree.Tree"]` is explicitly passed in [`src/03_train_mlflow.py`](src/03_train_mlflow.py).
- **PostgreSQL with `pgvector` from day one:** Uses `pgvector/pgvector:pg16` as MLflow's backend so Phase 3 (RAG over market news) can reuse the exact same database without rebuilding infrastructure.
- **Branch vs. Merge quick rule:** Keep `crypto-24x7` separate to compare both editions with manual runs; **merge [PR #9](https://github.com/SchemedCoder/market-mlops-phase1/pull/9) into `main`** when you want Crypto 24/7 + the `0 */6 * * *` cron schedule to run automatically.

</details>

<details>
<summary><strong>🛠 Troubleshooting</strong></summary>

| Issue | Fix |
| :--- | :--- |
| `yfinance` DNS/timeout error | Retry the command — transient Yahoo Finance timeouts clear quickly. |
| `MLflow` server cannot connect to Postgres | Confirm `docker compose ps` reports `mlops_postgres` as `healthy` on port `5432`. |
| Scheduled cron run isn't firing | GitHub Actions `schedule` triggers only run on the default branch (`main`). Merge [PR #9](https://github.com/SchemedCoder/market-mlops-phase1/pull/9) or use manual **Run workflow**. |
| `ruff` / `pytest` command not found | Activate `.venv` or run via `make lint` / `make test`. |

</details>

---

## 🗺 Roadmap

- [x] **Phase 1 — Offline Data Prep & Training:** `yfinance` → DuckDB 2.0 → `RandomForestClassifier` → MLflow 3.18 + PostgreSQL 16 (`pgvector`)
- [x] **CI/CD & Automation:** Ruff linting, Compose validation, offline `pytest`, Dependabot, and scheduled/manual GitHub Actions retraining
- [x] **24/7 Crypto Branch:** `BTC-USD` / `ETH-USD` / `SOL-USD` support on `crypto-24x7` ([PR #9](https://github.com/SchemedCoder/market-mlops-phase1/pull/9))
- [ ] **Phase 2 — Real-Time Serving:** **Redis** online feature store & inference cache + **FastAPI** serving the registered model + live auto-refreshing mobile dashboard
- [ ] **Phase 3 — Market News RAG:** **pgvector** or **Qdrant** hybrid retrieval to explain volatility spikes and direction alerts
