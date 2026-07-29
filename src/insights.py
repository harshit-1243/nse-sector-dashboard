"""
insights.py
-----------
STEP 4 of the pipeline: write outputs/INSIGHTS.md.

IMPORTANT: this script does NOT hard-code any numbers. It reads the four CSVs
that analyze.py produced and injects the REAL computed figures into the draft.
That guarantees every number in INSIGHTS.md traces back to the actual analysis.

The output is clearly marked as a DRAFT for the analyst to review and rewrite
in their own words.
"""

import pandas as pd

try:
    from . import config
except ImportError:
    import config


def _load_outputs():
    """Read the four analysis CSVs back in for narrative generation."""
    return {
        "returns": pd.read_csv(config.SECTOR_RETURNS_CSV),
        "vol": pd.read_csv(config.SECTOR_VOLATILITY_CSV),
        "corr": pd.read_csv(config.SECTOR_CORRELATION_CSV),
        "top_bottom": pd.read_csv(config.TOP_BOTTOM_CSV),
    }


def build_insights(failed_tickers=None) -> str:
    """Assemble the INSIGHTS.md text from real numbers and write it to disk."""
    failed_tickers = failed_tickers or []
    o = _load_outputs()
    ret, vol, corr, tb = o["returns"], o["vol"], o["corr"], o["top_bottom"]

    # --- pull the headline figures straight from the CSVs -------------------
    ret = ret.sort_values("avg_cumulative_return_pct", ascending=False)
    best_sec = ret.iloc[0]
    worst_sec = ret.iloc[-1]
    return_gap = best_sec["avg_cumulative_return_pct"] - worst_sec["avg_cumulative_return_pct"]

    vol_sorted = vol.sort_values("annualized_volatility_pct", ascending=False)
    most_vol = vol_sorted.iloc[0]
    least_vol = vol_sorted.iloc[-1]

    # Return-per-unit-risk (a simple efficiency ratio) for each sector.
    eff = ret.merge(vol, on="Sector")
    eff["return_per_risk"] = (eff["avg_cumulative_return_pct"]
                              / eff["annualized_volatility_pct"]).round(2)
    eff = eff.sort_values("return_per_risk", ascending=False)
    most_eff = eff.iloc[0]
    least_eff = eff.iloc[-1]

    # Off-diagonal correlation pairs only (a<b to avoid duplicates/self-pairs).
    off = corr[corr["sector_a"] < corr["sector_b"]].copy()
    low_pair = off.loc[off["corr"].idxmin()]
    high_pair = off.loc[off["corr"].idxmax()]

    # Widest within-sector dispersion (best minus worst stock in a sector).
    disp_rows = []
    for sector, g in tb.groupby("Sector"):
        b = g[g["rank"] == "best"].iloc[0]
        w = g[g["rank"] == "worst"].iloc[0]
        disp_rows.append({
            "Sector": sector,
            "best_ticker": b["Ticker"], "best_pct": b["cumulative_return_pct"],
            "worst_ticker": w["Ticker"], "worst_pct": w["cumulative_return_pct"],
            "spread": b["cumulative_return_pct"] - w["cumulative_return_pct"],
        })
    disp = pd.DataFrame(disp_rows).sort_values("spread", ascending=False)
    widest = disp.iloc[0]

    # --- data-coverage caveat (honest reporting of failed tickers) ----------
    if failed_tickers:
        caveat = (
            f"> **Data caveat:** {len(failed_tickers)} ticker(s) could not be "
            f"downloaded from Yahoo Finance and are EXCLUDED from the analysis: "
            f"`{', '.join(failed_tickers)}`. No values were fabricated to fill "
            f"the gap. Any sector containing an excluded ticker is averaged over "
            f"its remaining constituents, so treat those sector figures with "
            f"that reduced sample in mind."
        )
    else:
        caveat = "> **Data coverage:** all 20 tickers downloaded successfully."

    # --- assemble the markdown ---------------------------------------------
    md = f"""# Indian Market Sector Performance — Insights (DRAFT)

> ⚠️ **THIS IS AN AUTO-GENERATED DRAFT.** Every figure below is pulled directly
> from the analysis CSVs in `outputs/`. Review the numbers, sanity-check the
> reasoning, and rewrite the prose in your own words before using it in a
> portfolio or interview.

{caveat}

## The question
Across five NSE sectors (IT, Banking, FMCG, Auto, Pharma) over
**{config.START_DATE} to {config.END_DATE}** (end-exclusive, i.e. through
2025-12-31), which sectors delivered the best **return**, which carried the most
**risk**, and how much **diversification** did investors get from spreading
across sectors rather than concentrating in one?

## Method (1 paragraph)
Daily split/dividend-adjusted closing prices for 20 large-cap NSE stocks (4 per
sector) were downloaded via `yfinance`. Each stock's **cumulative return** is
`last Close / first Close − 1`; each stock's **risk** is the annualized
volatility of its daily returns (`std × √252`). Metrics are computed per stock
and then averaged to the sector level, so a sector figure is the mean of its
constituents rather than a single blended index. **Diversification** is measured
as the Pearson correlation between sectors' monthly average returns — lower
correlation means the sectors move less in lockstep and combine to smooth a
portfolio. All numbers below come straight from the analysis outputs.

## Candidate insights (each backed by the computed figures)

**1. Sector returns were wildly dispersed — leadership beat the laggard by ~{return_gap:.0f} percentage points.**
{best_sec['Sector']} led with an average cumulative return of
**{best_sec['avg_cumulative_return_pct']:.2f}%**, while {worst_sec['Sector']} trailed at
**{worst_sec['avg_cumulative_return_pct']:.2f}%** — a spread of roughly
**{return_gap:.1f} pp** over the ~3-year window. Dispersion was large *within*
sectors too: the widest gap was in **{widest['Sector']}**, where
{widest['best_ticker']} returned **{widest['best_pct']:.2f}%** versus
{widest['worst_ticker']} at **{widest['worst_pct']:.2f}%**
(a {widest['spread']:.0f} pp spread). *Takeaway: sector choice — and stock
selection within a sector — mattered enormously.*

**2. Higher return came with higher risk, but efficiency varied.**
The most volatile sector was **{most_vol['Sector']}** at
**{most_vol['annualized_volatility_pct']:.2f}%** annualized, and the calmest was
**{least_vol['Sector']}** at **{least_vol['annualized_volatility_pct']:.2f}%**.
On a simple return-per-unit-of-risk basis (cumulative return ÷ annualized
volatility), **{most_eff['Sector']}** was the most efficient
(**{most_eff['return_per_risk']:.2f}** of return per point of volatility) while
**{least_eff['Sector']}** was the least (**{least_eff['return_per_risk']:.2f}**).
*Takeaway: risk broadly tracked return, but the ranking on a risk-adjusted basis
was not identical to the raw-return ranking — {least_eff['Sector']}, for
instance, took on real volatility ({vol.set_index('Sector').loc[least_eff['Sector'], 'annualized_volatility_pct']:.2f}%)
for comparatively little cumulative payoff. (Note: this ratio uses whole-window
cumulative return over annualized vol, so it favours high total returns — a
formal Sharpe ratio would annualize the return too.)*

**3. Diversification was real: some sector pairs barely moved together.**
The **least-correlated** sector pair was
**{low_pair['sector_a']} ↔ {low_pair['sector_b']}** at a correlation of just
**{low_pair['corr']:.3f}**, meaning a portfolio split across those two would have
smoothed month-to-month swings the most. The **most-correlated** pair was
**{high_pair['sector_a']} ↔ {high_pair['sector_b']}** at **{high_pair['corr']:.3f}**,
offering the least diversification benefit. *Takeaway: combining low-correlation
sectors (e.g. {low_pair['sector_a']} + {low_pair['sector_b']}) is where the
diversification payoff was largest.*

---
*Generated by `src/insights.py` from `outputs/*.csv`. Numbers are live — re-run
the pipeline and this file regenerates with updated figures.*
"""

    with open(config.INSIGHTS_MD, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"Wrote insights draft -> {config.INSIGHTS_MD}")
    return md


if __name__ == "__main__":
    build_insights()
