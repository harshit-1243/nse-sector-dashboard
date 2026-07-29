"""
collect.py
----------
STEP 1 of the pipeline: download raw daily price data.

For each of the 20 tickers we download daily Close + Volume from Yahoo Finance,
tag every row with its Ticker and Sector, and save the combined result to
data/nse_raw.csv.

Design decisions worth explaining in an interview:
  * We download ONE ticker at a time (not all 20 in a single call). This is
    slightly slower but lets us know exactly which ticker failed and retry it
    in isolation.
  * We use auto_adjust=True, so "Close" is the split/dividend-ADJUSTED close.
    That is the correct price series for return & risk analysis -- otherwise a
    stock split would look like a giant one-day crash and corrupt the returns.
  * Failures are RETRIED with backoff and then LOGGED. We never silently drop a
    ticker and never fabricate/impute prices to paper over a gap.
"""

import sys
import time

import pandas as pd
import yfinance as yf

# Support both "python src/collect.py" and "import src.collect".
try:
    from . import config
except ImportError:
    import config


# Retry policy for a single ticker download.
MAX_RETRIES = 3
RETRY_BACKOFF_SEC = 5      # base wait; grows linearly with each attempt
PER_TICKER_PAUSE_SEC = 1   # small gap between tickers to be gentle on the API


def _download_one(ticker: str) -> pd.DataFrame:
    """
    Download a single ticker's daily Close + Volume.

    Returns a tidy DataFrame [Date, Ticker, Sector, Close, Volume], or raises
    the last exception / a ValueError if no data comes back after all retries.
    """
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # auto_adjust=True  -> Close is adjusted for splits & dividends.
            # progress=False    -> no per-ticker progress bar spam.
            raw = yf.download(
                ticker,
                start=config.START_DATE,
                end=config.END_DATE,
                auto_adjust=True,
                progress=False,
            )

            # Empty frame = Yahoo returned nothing (bad ticker, throttling, etc.)
            if raw is None or raw.empty:
                raise ValueError("empty dataframe returned")

            # For a single ticker, recent yfinance returns MultiIndex columns
            # like ('Close', 'TCS.NS'). Flatten to just the price-field level.
            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)

            # Keep only what we need and turn the DatetimeIndex into a column.
            df = raw[["Close", "Volume"]].copy()
            df = df.reset_index()          # Date becomes a real column
            df = df.rename(columns={"index": "Date"})

            # Tag provenance so every row knows which stock & sector it belongs to.
            df["Ticker"] = ticker
            df["Sector"] = config.TICKER_SECTOR[ticker]

            # Final column order.
            df = df[["Date", "Ticker", "Sector", "Close", "Volume"]]

            print(f"  [ok]   {ticker:<14} {len(df):>4} rows "
                  f"(attempt {attempt})")
            return df

        except Exception as exc:  # noqa: BLE001 - we want to catch & retry all
            last_error = exc
            wait = RETRY_BACKOFF_SEC * attempt
            print(f"  [warn] {ticker:<14} attempt {attempt}/{MAX_RETRIES} "
                  f"failed: {exc}. Retrying in {wait}s...")
            time.sleep(wait)

    # Exhausted all retries -> signal failure to the caller.
    raise RuntimeError(f"{ticker}: giving up after {MAX_RETRIES} attempts "
                       f"(last error: {last_error})")


def collect() -> pd.DataFrame:
    """
    Download all tickers, save the raw CSV, and return the combined DataFrame.

    Prints a summary of how many tickers succeeded/failed. Failed tickers are
    reported by name -- they are NOT dropped silently and NOT back-filled with
    fake data.
    """
    config.ensure_dirs()

    print(f"Collecting {len(config.ALL_TICKERS)} tickers "
          f"{config.START_DATE} -> {config.END_DATE} (end exclusive)\n")

    frames = []
    failed = []

    for ticker in config.ALL_TICKERS:
        try:
            frames.append(_download_one(ticker))
        except Exception as exc:  # noqa: BLE001
            print(f"  [FAIL] {ticker:<14} {exc}")
            failed.append(ticker)
        time.sleep(PER_TICKER_PAUSE_SEC)

    if not frames:
        # Nothing downloaded at all -> hard stop. Better to fail loudly than to
        # write an empty/garbage CSV that later steps would silently trust.
        raise SystemExit(
            "\nERROR: no data downloaded for ANY ticker. Aborting.\n"
            "Check your internet connection or Yahoo Finance availability."
        )

    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(config.RAW_CSV, index=False)

    # ----- Summary -----
    print("\n" + "-" * 55)
    print(f"Raw rows collected : {len(combined):,}")
    print(f"Tickers succeeded  : {len(config.ALL_TICKERS) - len(failed)}"
          f"/{len(config.ALL_TICKERS)}")
    if failed:
        print(f"Tickers FAILED     : {', '.join(failed)}")
        print("  -> These are reported, not fabricated. Re-run to retry them.")
    else:
        print("Tickers FAILED     : none")
    print(f"Saved raw CSV      : {config.RAW_CSV}")
    print("-" * 55)

    return combined


if __name__ == "__main__":
    collect()
