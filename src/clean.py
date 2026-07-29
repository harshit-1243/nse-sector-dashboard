"""
clean.py
--------
STEP 2 of the pipeline: turn raw downloaded data into a tidy, analysis-ready
table (data/nse_clean.csv).

What this step does, per ticker (so nothing leaks across stocks):
  1. Parse Date to real datetime and sort by Ticker then Date.
  2. Drop rows with a missing Close (no price = unusable row).
  3. Forward-fill ONLY short internal gaps (<= 2 consecutive days). Longer gaps
     are left as NaN rather than invented -- we don't manufacture prices.
  4. Add derived columns:
       - daily_return = Close.pct_change()          (day-over-day % change)
       - norm_price   = Close / first_close * 100    (rebased to 100 at start)
       - month        = year-month period            (for monthly aggregation)

All per-ticker operations use groupby("Ticker") so a stock's first return is
NaN (no prior day) and returns never bleed from one stock into the next.
"""

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:
    import config


# A gap of <=2 consecutive missing days is "short" and safe to forward-fill
# (e.g. a stray hole in the vendor feed). Anything longer we leave as NaN.
MAX_FFILL_GAP = 2


def _fill_short_gaps(close: pd.Series) -> tuple[pd.Series, int]:
    """
    Forward-fill runs of missing values that are <= MAX_FFILL_GAP long.

    Returns (filled_series, n_values_filled).

    Note: this operates on a SINGLE ticker's Close series that has already been
    sorted by date. We only reach here for internal gaps because leading NaNs
    (before the stock's first real price) can't be forward-filled anyway.
    """
    is_na = close.isna()
    if not is_na.any():
        return close, 0

    # Group each maximal run of consecutive NaNs and measure its length.
    # `run_id` increments every time we transition NaN<->non-NaN, so all NaNs
    # in one contiguous gap share the same id.
    run_id = (is_na != is_na.shift()).cumsum()
    gap_len = close.groupby(run_id).transform(
        lambda s: s.isna().sum() if s.isna().any() else 0
    )

    # A NaN is fillable only if it belongs to a short gap.
    fillable = is_na & (gap_len <= MAX_FFILL_GAP)

    filled = close.copy()
    # Forward-fill everywhere, then keep the fill only where it was allowed.
    ffilled = close.ffill()
    filled[fillable] = ffilled[fillable]

    n_filled = int(fillable.sum())
    return filled, n_filled


def clean(raw: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    Clean the raw data and write data/nse_clean.csv.

    If `raw` is None, reads data/nse_raw.csv from disk. Returns the tidy frame.
    """
    config.ensure_dirs()

    if raw is None:
        raw = pd.read_csv(config.RAW_CSV)

    df = raw.copy()

    # --- 1. Types & ordering -------------------------------------------------
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values(["Ticker", "Date"]).reset_index(drop=True)

    n_start = len(df)

    # --- 2. Drop rows with no Close at all ----------------------------------
    n_missing_close = int(df["Close"].isna().sum())
    df = df.dropna(subset=["Close"]).reset_index(drop=True)

    # --- 3. Forward-fill short internal gaps, per ticker --------------------
    # (After dropping NaN Close above there are usually none left, but we run
    #  this so the logic is correct even when the feed leaves internal holes,
    #  and so we can report the count honestly.)
    filled_parts = []
    total_filled = 0
    for ticker, g in df.groupby("Ticker", sort=False):
        g = g.copy()
        g["Close"], n = _fill_short_gaps(g["Close"])
        total_filled += n
        filled_parts.append(g)
    df = pd.concat(filled_parts, ignore_index=True)

    # Any Close still NaN belonged to a LONG gap -> drop, don't invent.
    n_long_gap = int(df["Close"].isna().sum())
    if n_long_gap:
        df = df.dropna(subset=["Close"]).reset_index(drop=True)

    # --- 4. Per-ticker derived columns (grouped so nothing leaks) -----------
    grp = df.groupby("Ticker", sort=False)["Close"]

    # Day-over-day return. First day of each ticker is NaN (no prior close).
    df["daily_return"] = grp.pct_change()

    # Rebase each ticker's price to 100 at its own first valid close, so all
    # 19 stocks start at the same level and are visually comparable.
    df["norm_price"] = grp.transform(lambda s: s / s.iloc[0] * 100)

    # Year-month period, handy for monthly roll-ups. Stored as string (e.g.
    # "2023-01") so it survives the CSV round-trip cleanly.
    df["month"] = df["Date"].dt.to_period("M").astype(str)

    # --- 5. Final tidy column order & export --------------------------------
    df = df[[
        "Date", "Ticker", "Sector", "Close", "Volume",
        "daily_return", "norm_price", "month",
    ]]
    df.to_csv(config.CLEAN_CSV, index=False)

    # ----- Summary -----
    print("\n" + "-" * 55)
    print("CLEAN STEP")
    print(f"Rows in            : {n_start:,}")
    print(f"Rows dropped (no Close): {n_missing_close:,}")
    print(f"Short-gap values ffilled (<= {MAX_FFILL_GAP} days): {total_filled:,}")
    print(f"Rows dropped (long gap): {n_long_gap:,}")
    print(f"Rows out           : {len(df):,}")
    print(f"Tickers            : {df['Ticker'].nunique()}")
    print(f"Saved clean CSV    : {config.CLEAN_CSV}")
    print("-" * 55)

    return df


if __name__ == "__main__":
    clean()
