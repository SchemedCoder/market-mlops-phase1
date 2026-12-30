import argparse
import os

import pandas as pd
import yfinance as yf

DEFAULT_TICKER = os.getenv("MARKET_TICKER", "BTC-USD")  # e.g. "ETH-USD", "SOL-USD", "^NSEI"
DEFAULT_PERIOD = os.getenv("MARKET_PERIOD", "60d")
DEFAULT_INTERVAL = os.getenv("MARKET_INTERVAL", "5m")
DEFAULT_RAW_PATH = os.getenv("RAW_DATA_PATH", "data/raw/market_5m.parquet")


def fetch_market_data(
    ticker: str = DEFAULT_TICKER,
    period: str = DEFAULT_PERIOD,
    interval: str = DEFAULT_INTERVAL,
    raw_path: str = DEFAULT_RAW_PATH,
) -> int:
    os.makedirs(os.path.dirname(raw_path) or ".", exist_ok=True)
    print(f"Fetching {period} of {interval} intraday data for {ticker}...")

    df = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False,
    )

    if df.empty:
        raise ValueError(f"No data returned for {ticker}. Check internet or ticker symbol.")

    # Flatten MultiIndex columns if present in newer yfinance versions
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index()
    df.columns = [str(c).lower().replace(" ", "_") for c in df.columns]

    # Standardize timestamp column name
    time_col = "datetime" if "datetime" in df.columns else "date"
    df = df.rename(columns={time_col: "timestamp"})
    df["ticker"] = ticker

    df.to_parquet(raw_path, index=False)
    print(f"Saved {len(df):,} rows to {raw_path}")
    return len(df)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch intraday OHLCV market candles to Parquet.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER, help="Market ticker (e.g. BTC-USD)")
    parser.add_argument("--period", default=DEFAULT_PERIOD, help="Lookback period (e.g. 60d)")
    parser.add_argument("--interval", default=DEFAULT_INTERVAL, help="Candle interval (e.g. 5m)")
    parser.add_argument("--output", default=DEFAULT_RAW_PATH, help="Output Parquet path")
    args = parser.parse_args()

    fetch_market_data(
        ticker=args.ticker,
        period=args.period,
        interval=args.interval,
        raw_path=args.output,
    )


if __name__ == "__main__":
    main()
