import argparse
import os

import duckdb

DEFAULT_RAW_PATH = os.getenv("RAW_DATA_PATH", "data/raw/market_5m.parquet")
DEFAULT_PROCESSED_PATH = os.getenv("PROCESSED_DATA_PATH", "data/processed/features.parquet")


def _escape_sql_path(path: str) -> str:
    return path.replace("\\", "/").replace("'", "''")


def build_feature_sql(raw_path: str) -> str:
    safe_raw = _escape_sql_path(raw_path)
    return f"""
WITH base AS (
    SELECT
        timestamp,
        ticker,
        open,
        high,
        low,
        close,
        volume,
        (close - LAG(close, 1) OVER (ORDER BY timestamp))
            / NULLIF(LAG(close, 1) OVER (ORDER BY timestamp), 0) AS ret_1,
        (close - LAG(close, 3) OVER (ORDER BY timestamp))
            / NULLIF(LAG(close, 3) OVER (ORDER BY timestamp), 0) AS ret_3,
        (high - low) / NULLIF(open, 0) AS hl_range_pct,
        (close - open) / NULLIF(open, 0) AS body_pct,
        AVG(close) OVER (ORDER BY timestamp ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) AS sma_5,
        AVG(close) OVER (ORDER BY timestamp ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS sma_20,
        LEAD(close, 1) OVER (ORDER BY timestamp) AS next_close
    FROM read_parquet('{safe_raw}')
),
features AS (
    SELECT
        timestamp,
        ticker,
        close,
        ret_1,
        ret_3,
        hl_range_pct,
        body_pct,
        (sma_5 - sma_20) / NULLIF(sma_20, 0) AS sma_spread,
        STDDEV_SAMP(ret_1) OVER (
            ORDER BY timestamp ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS rolling_vol_1h,
        next_close,
        CASE WHEN next_close > close THEN 1 ELSE 0 END AS target_up
    FROM base
)
SELECT
    timestamp,
    ticker,
    close,
    ret_1,
    ret_3,
    hl_range_pct,
    body_pct,
    sma_spread,
    rolling_vol_1h,
    target_up
FROM features
WHERE ret_1 IS NOT NULL
  AND ret_3 IS NOT NULL
  AND rolling_vol_1h IS NOT NULL
  AND sma_spread IS NOT NULL
  AND next_close IS NOT NULL
ORDER BY timestamp
"""


def build_features(
    raw_path: str = DEFAULT_RAW_PATH,
    processed_path: str = DEFAULT_PROCESSED_PATH,
) -> int:
    os.makedirs(os.path.dirname(processed_path) or ".", exist_ok=True)
    safe_processed = _escape_sql_path(processed_path)
    feature_sql = build_feature_sql(raw_path)

    con = duckdb.connect()
    try:
        # DuckDB 2.0+: use con.execute() directly for materialization & counts
        con.execute(f"COPY ({feature_sql}) TO '{safe_processed}' (FORMAT PARQUET)")
        row_count = con.execute(
            f"SELECT COUNT(*) FROM read_parquet('{safe_processed}')"
        ).fetchone()[0]
    finally:
        con.close()

    print(f"DuckDB feature prep complete: {row_count:,} rows -> {processed_path}")
    return int(row_count)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute technical indicator ML features from raw Parquet candles using DuckDB."
    )
    parser.add_argument("--input", default=DEFAULT_RAW_PATH, help="Raw Parquet input path")
    parser.add_argument(
        "--output",
        default=DEFAULT_PROCESSED_PATH,
        help="Processed features Parquet output path",
    )
    args = parser.parse_args()

    build_features(raw_path=args.input, processed_path=args.output)


if __name__ == "__main__":
    main()
