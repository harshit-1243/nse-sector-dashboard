"""
config.py
---------
Single source of truth for the whole pipeline: the universe of stocks,
their sector labels, the date window, and all file paths.

Every other script (collect / clean / analyze / insights) imports from here so
that there is exactly ONE place to change a ticker, a sector, or a date.
"""

from pathlib import Path

# --------------------------------------------------------------------------- #
# 1. The stock universe: 20 NSE stocks grouped into 5 sectors.
#    Keys are sector names; values are the list of Yahoo Finance tickers
#    (".NS" suffix = National Stock Exchange of India).
# --------------------------------------------------------------------------- #
SECTOR_TICKERS = {
    "IT":       ["TCS.NS", "INFY.NS", "WIPRO.NS", "HCLTECH.NS"],
    "Banking":  ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS"],
    "FMCG":     ["HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS"],
    "Auto":     ["MARUTI.NS", "TATAMOTORS.NS", "M&M.NS", "BAJAJ-AUTO.NS"],
    "Pharma":   ["SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS"],
}

# Flat helper: {ticker -> sector}. Built once so lookups are trivial elsewhere.
TICKER_SECTOR = {
    ticker: sector
    for sector, tickers in SECTOR_TICKERS.items()
    for ticker in tickers
}

# Flat list of all 20 tickers, preserving sector order.
ALL_TICKERS = list(TICKER_SECTOR.keys())

# --------------------------------------------------------------------------- #
# 2. Date window (FY2023-2026). yfinance treats `end` as EXCLUSIVE, so
#    2026-01-01 gives us data up to and including 2025-12-31.
# --------------------------------------------------------------------------- #
START_DATE = "2023-01-01"
END_DATE = "2026-01-01"

# Trading days per year — standard constant for annualizing daily volatility.
TRADING_DAYS_PER_YEAR = 252

# --------------------------------------------------------------------------- #
# 3. File paths. Resolved relative to the project root (parent of /src) so the
#    pipeline runs the same no matter what directory you launch it from.
# --------------------------------------------------------------------------- #
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

RAW_CSV = DATA_DIR / "nse_raw.csv"
CLEAN_CSV = DATA_DIR / "nse_clean.csv"

# Analysis outputs (these feed Tableau).
SECTOR_RETURNS_CSV = OUTPUTS_DIR / "sector_returns.csv"
SECTOR_VOLATILITY_CSV = OUTPUTS_DIR / "sector_volatility.csv"
SECTOR_CORRELATION_CSV = OUTPUTS_DIR / "sector_correlation.csv"
TOP_BOTTOM_CSV = OUTPUTS_DIR / "top_bottom.csv"
INSIGHTS_MD = OUTPUTS_DIR / "INSIGHTS.md"


def ensure_dirs():
    """Create data/ and outputs/ if they don't exist yet (idempotent)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
