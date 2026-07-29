# Indian Market Sector Performance Dashboard — Data Pipeline

A data-analyst portfolio project comparing **return, risk, and diversification**
across **5 NSE sectors** (20 large-cap stocks) over **FY2023–2026**
(2023-01-01 → 2025-12-31). This repo covers the full data pipeline **up to the
Tableau-ready exports**; the CSVs in `outputs/` are the inputs for the Tableau
dashboard.

## The universe (20 stocks, 5 sectors)

| Sector  | Tickers (`.NS` = NSE) |
|---------|-----------------------|
| IT      | TCS, INFY, WIPRO, HCLTECH |
| Banking | HDFCBANK, ICICIBANK, SBIN, KOTAKBANK |
| FMCG    | HINDUNILVR, ITC, NESTLEIND, BRITANNIA |
| Auto    | MARUTI, TATAMOTORS, M&M, BAJAJ-AUTO |
| Pharma  | SUNPHARMA, DRREDDY, CIPLA, DIVISLAB |

## Project structure

```
nse-sector-dashboard/
├── run_pipeline.py      # ONE command runs collect → clean → analyze → insights
├── requirements.txt     # pandas, numpy, yfinance
├── README.md
├── src/
│   ├── config.py        # tickers, sectors, dates, file paths (single source of truth)
│   ├── collect.py       # STEP 1: download daily Close+Volume -> data/nse_raw.csv
│   ├── clean.py         # STEP 2: tidy + derived columns    -> data/nse_clean.csv
│   ├── analyze.py       # STEP 3: 4 analyses                -> outputs/*.csv
│   └── insights.py      # STEP 4: factual draft             -> outputs/INSIGHTS.md
├── data/                # generated: nse_raw.csv, nse_clean.csv
└── outputs/             # generated: the 4 Tableau CSVs + INSIGHTS.md
```

## Quick start (reproducible, one command)

```bash
pip install -r requirements.txt
python run_pipeline.py
```

That downloads fresh data and regenerates every CSV and the insights draft, then
prints a final summary (rows collected, any failed tickers, and the headline
number for each of the 4 analyses).

To iterate on the analysis **without** re-downloading:

```bash
python run_pipeline.py --skip-collect
```

You can also run any step on its own, e.g. `python src/clean.py`.

## What each step produces

**1. Collect (`src/collect.py`) → `data/nse_raw.csv`**
Downloads daily **Close + Volume** per ticker, one ticker at a time, with retry
+ backoff. Every row is tagged with `Ticker` and `Sector`. Failed downloads are
**retried then reported by name — never silently dropped or back-filled with
fabricated data.**

**2. Clean (`src/clean.py`) → `data/nse_clean.csv`**
- `Date` parsed to datetime, sorted by `Ticker` then `Date`.
- Rows with missing `Close` dropped; only **short internal gaps (≤ 2 days)** are
  forward-filled, and the count filled is logged. Longer gaps stay `NaN` (not
  invented).
- Per-ticker derived columns (grouped so returns never leak across stocks):
  - `daily_return = Close.pct_change()`
  - `norm_price = Close / first valid Close × 100` (rebased to 100 at start)
  - `month` = year-month period
- Tidy columns: `Date, Ticker, Sector, Close, Volume, daily_return, norm_price, month`.

**3. Analyze (`src/analyze.py`) → `outputs/*.csv`** (these feed Tableau)
- `sector_returns.csv` — average cumulative return per sector.
- `sector_volatility.csv` — annualized volatility per sector (`std × √252`).
- `sector_correlation.csv` — 5×5 correlation of monthly sector-average returns,
  in **long format** (`sector_a, sector_b, corr`) for easy Tableau heatmaps.
- `top_bottom.csv` — best and worst stock (by cumulative return) in each sector.

**4. Insights (`src/insights.py`) → `outputs/INSIGHTS.md`**
A **factual DRAFT**: the question, a 1-paragraph method, and 3 candidate insights
— each citing the **real computed numbers** read back from the CSVs (nothing
hard-coded). Clearly marked as a draft to review and rewrite.

## Methodology notes (for interview defence)

- **Adjusted prices.** `yfinance` is called with `auto_adjust=True`, so `Close`
  is the **split/dividend-adjusted** price. This is the correct series for
  return/risk work — otherwise a stock split would look like a huge one-day
  crash and corrupt every return downstream.
- **Sector metrics are averages of constituents.** Each metric is computed per
  stock, then averaged to the sector — a sector figure is the mean of its
  stocks, not a single blended index.
- **Annualized volatility** uses the standard 252 trading days:
  `std(daily_return) × √252`.
- **Correlation** is Pearson correlation of **monthly** sector-average returns
  (monthly return per stock = compounded daily returns within the month), which
  is less noisy than correlating daily returns.
- **No fabricated data.** If a ticker fails to download it is reported and
  excluded; sectors are then averaged over their remaining stocks. See the data
  caveat at the top of `outputs/INSIGHTS.md`.

## Requirements

- Python 3.9+
- `pandas`, `numpy`, `yfinance` (see `requirements.txt`)
- Internet access for the collect step (Yahoo Finance).
