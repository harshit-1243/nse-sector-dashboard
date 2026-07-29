"""
analyze.py
----------
STEP 3 of the pipeline: compute the four analyses that feed Tableau and save
each as a small, tidy CSV in outputs/.

Outputs:
  1. sector_returns.csv     - avg cumulative return per sector over the window
  2. sector_volatility.csv  - annualized volatility per sector (std * sqrt(252))
  3. sector_correlation.csv - 5x5 correlation of monthly sector returns (long)
  4. top_bottom.csv         - best & worst stock in each sector

Each metric is first computed PER STOCK, then aggregated to the SECTOR level,
so the sector numbers are honest averages of their constituents (not a single
blended series). Every choice is commented so it can be defended in an
interview.
"""

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:
    import config


def _load_clean() -> pd.DataFrame:
    """Load the tidy clean CSV and restore the Date dtype."""
    df = pd.read_csv(config.CLEAN_CSV, parse_dates=["Date"])
    return df


# --------------------------------------------------------------------------- #
# Per-stock building blocks
# --------------------------------------------------------------------------- #
def _stock_cumulative_return(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cumulative return for each stock over the whole window:
        (last Close / first Close) - 1
    Returned as a tidy frame [Ticker, Sector, cumulative_return].
    """
    def cum(g):
        first, last = g["Close"].iloc[0], g["Close"].iloc[-1]
        return last / first - 1.0

    out = (
        df.groupby(["Sector", "Ticker"], sort=False)
        .apply(cum, include_groups=False)
        .reset_index(name="cumulative_return")
    )
    return out


def _stock_annualized_vol(df: pd.DataFrame) -> pd.DataFrame:
    """
    Annualized volatility for each stock:
        std(daily_return) * sqrt(252)
    Returned as [Ticker, Sector, annualized_volatility].
    """
    out = (
        df.groupby(["Sector", "Ticker"], sort=False)["daily_return"]
        .std()  # sample std of daily returns
        .mul(np.sqrt(config.TRADING_DAYS_PER_YEAR))
        .reset_index(name="annualized_volatility")
    )
    return out


# --------------------------------------------------------------------------- #
# 1. Sector returns
# --------------------------------------------------------------------------- #
def sector_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Average cumulative return per sector = mean of its stocks' cumulative
    returns. Saved to sector_returns.csv.
    """
    stock = _stock_cumulative_return(df)
    out = (
        stock.groupby("Sector")["cumulative_return"]
        .mean()
        .reset_index()
        .rename(columns={"cumulative_return": "avg_cumulative_return"})
        .sort_values("avg_cumulative_return", ascending=False)
        .reset_index(drop=True)
    )
    # Add a human-friendly percentage column for Tableau labels.
    out["avg_cumulative_return_pct"] = (out["avg_cumulative_return"] * 100).round(2)
    out["avg_cumulative_return"] = out["avg_cumulative_return"].round(6)
    out.to_csv(config.SECTOR_RETURNS_CSV, index=False)
    return out


# --------------------------------------------------------------------------- #
# 2. Sector volatility
# --------------------------------------------------------------------------- #
def sector_volatility(df: pd.DataFrame) -> pd.DataFrame:
    """
    Annualized volatility per sector = mean of its stocks' annualized vols.
    Saved to sector_volatility.csv.
    """
    stock = _stock_annualized_vol(df)
    out = (
        stock.groupby("Sector")["annualized_volatility"]
        .mean()
        .reset_index()
        .rename(columns={"annualized_volatility": "annualized_volatility"})
        .sort_values("annualized_volatility", ascending=False)
        .reset_index(drop=True)
    )
    out["annualized_volatility_pct"] = (out["annualized_volatility"] * 100).round(2)
    out["annualized_volatility"] = out["annualized_volatility"].round(6)
    out.to_csv(config.SECTOR_VOLATILITY_CSV, index=False)
    return out


# --------------------------------------------------------------------------- #
# 3. Sector correlation (monthly)
# --------------------------------------------------------------------------- #
def _monthly_sector_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a months x sectors table of monthly returns.

    Steps:
      * monthly return PER STOCK  = compounded daily returns within the month:
            prod(1 + daily_return) - 1
        (first month drops the leading NaN return automatically via fillna(0)
         on the very first day only -- see note below).
      * monthly return PER SECTOR = average of that month's stock returns.
    """
    tmp = df.copy()
    # The very first row of each ticker has NaN daily_return (no prior day).
    # Treat it as 0 so the compounding for that first month isn't wiped to NaN;
    # it represents "no change on day zero", not a real move.
    tmp["daily_return"] = tmp["daily_return"].fillna(0.0)

    # Compounded monthly return per stock.
    stock_monthly = (
        tmp.groupby(["Sector", "Ticker", "month"])["daily_return"]
        .apply(lambda r: (1.0 + r).prod() - 1.0)
        .reset_index(name="monthly_return")
    )

    # Average across the sector's stocks -> one series per sector.
    sector_monthly = (
        stock_monthly.groupby(["Sector", "month"])["monthly_return"]
        .mean()
        .reset_index()
    )

    # Pivot to wide: rows = month, columns = sector.
    wide = sector_monthly.pivot(index="month", columns="Sector",
                                values="monthly_return")
    return wide


def sector_correlation(df: pd.DataFrame) -> pd.DataFrame:
    """
    5x5 Pearson correlation of monthly sector-average returns, exported in LONG
    format (sector_a, sector_b, corr) which Tableau handles more easily than a
    square matrix. Saved to sector_correlation.csv.
    """
    wide = _monthly_sector_returns(df)
    corr = wide.corr()  # 5x5 symmetric matrix

    # Melt the square matrix into long format, keeping every pair (incl. self
    # =1.0 on the diagonal and both (A,B) and (B,A)) so Tableau can render a
    # full heatmap without gaps.
    long = (
        corr.reset_index()
        .melt(id_vars="Sector", var_name="sector_b", value_name="corr")
        .rename(columns={"Sector": "sector_a"})
    )
    long["corr"] = long["corr"].round(4)
    long = long.sort_values(["sector_a", "sector_b"]).reset_index(drop=True)
    long.to_csv(config.SECTOR_CORRELATION_CSV, index=False)
    return long


# --------------------------------------------------------------------------- #
# 4. Top / bottom stock per sector
# --------------------------------------------------------------------------- #
def top_bottom(df: pd.DataFrame) -> pd.DataFrame:
    """
    Best and worst performing stock (by cumulative return) in each sector.
    Saved to top_bottom.csv with columns:
        Sector, rank (best/worst), Ticker, cumulative_return, cumulative_return_pct
    """
    stock = _stock_cumulative_return(df)

    rows = []
    for sector, g in stock.groupby("Sector"):
        g = g.sort_values("cumulative_return", ascending=False)
        best, worst = g.iloc[0], g.iloc[-1]
        rows.append({"Sector": sector, "rank": "best",
                     "Ticker": best["Ticker"],
                     "cumulative_return": best["cumulative_return"]})
        rows.append({"Sector": sector, "rank": "worst",
                     "Ticker": worst["Ticker"],
                     "cumulative_return": worst["cumulative_return"]})

    out = pd.DataFrame(rows)
    out["cumulative_return_pct"] = (out["cumulative_return"] * 100).round(2)
    out["cumulative_return"] = out["cumulative_return"].round(6)
    out.to_csv(config.TOP_BOTTOM_CSV, index=False)
    return out


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #
def analyze() -> dict:
    """
    Run all four analyses, save the CSVs, print a compact summary, and return a
    dict of the result frames (used by insights.py and the pipeline summary).
    """
    config.ensure_dirs()
    df = _load_clean()

    results = {
        "sector_returns": sector_returns(df),
        "sector_volatility": sector_volatility(df),
        "sector_correlation": sector_correlation(df),
        "top_bottom": top_bottom(df),
    }

    # ----- Summary -----
    sr = results["sector_returns"]
    sv = results["sector_volatility"]
    tb = results["top_bottom"]
    corr = results["sector_correlation"]

    # Headline correlation = the most-diversifying (lowest) off-diagonal pair.
    off = corr[corr["sector_a"] < corr["sector_b"]]
    low = off.loc[off["corr"].idxmin()]

    print("\n" + "=" * 55)
    print("ANALYSIS SUMMARY")
    print("=" * 55)
    print("\n1) Sector returns (avg cumulative):")
    for _, r in sr.iterrows():
        print(f"     {r['Sector']:<9} {r['avg_cumulative_return_pct']:>7.2f}%")
    print("\n2) Sector volatility (annualized):")
    for _, r in sv.iterrows():
        print(f"     {r['Sector']:<9} {r['annualized_volatility_pct']:>7.2f}%")
    print("\n3) Lowest sector correlation (most diversifying pair):")
    print(f"     {low['sector_a']} <-> {low['sector_b']} : {low['corr']:.3f}")
    print("\n4) Top/bottom per sector:")
    for sector in tb["Sector"].unique():
        g = tb[tb["Sector"] == sector]
        b = g[g["rank"] == "best"].iloc[0]
        w = g[g["rank"] == "worst"].iloc[0]
        print(f"     {sector:<9} best {b['Ticker']:<14} "
              f"{b['cumulative_return_pct']:>7.2f}%   "
              f"worst {w['Ticker']:<14} {w['cumulative_return_pct']:>7.2f}%")
    print("=" * 55)

    return results


if __name__ == "__main__":
    analyze()
