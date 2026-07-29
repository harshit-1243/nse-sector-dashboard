"""
preview.py
----------
Quick matplotlib SANITY-CHECK charts (not the final Tableau deliverable).

Purpose: eyeball the cleaned data + analysis outputs to confirm nothing looks
broken before building the dashboard. Saves four PNGs to outputs/preview/:

  1. sector_normalized_price.png - avg rebased price path per sector (=100 start)
  2. sector_returns_bar.png       - avg cumulative return per sector
  3. risk_return_scatter.png      - return vs volatility, one dot per sector
  4. sector_correlation_heatmap.png - 5x5 monthly-return correlation

These are throwaway visual checks; the Tableau dashboard is driven by the CSVs
in outputs/, not by these images.
"""

import matplotlib
matplotlib.use("Agg")  # headless backend: write files, don't open a window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:
    import config

PREVIEW_DIR = config.OUTPUTS_DIR / "preview"


def _sector_palette(sectors):
    """Stable color per sector so charts are visually consistent."""
    cmap = plt.get_cmap("tab10")
    return {s: cmap(i) for i, s in enumerate(sorted(sectors))}


def main():
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    clean = pd.read_csv(config.CLEAN_CSV, parse_dates=["Date"])
    returns = pd.read_csv(config.SECTOR_RETURNS_CSV)
    vol = pd.read_csv(config.SECTOR_VOLATILITY_CSV)
    corr = pd.read_csv(config.SECTOR_CORRELATION_CSV)

    sectors = sorted(clean["Sector"].unique())
    colors = _sector_palette(sectors)

    # --- 1. Sector average normalized price path ---------------------------
    # Average the rebased-to-100 price across each sector's stocks per day.
    sector_norm = (clean.groupby(["Date", "Sector"])["norm_price"]
                   .mean().reset_index())
    fig, ax = plt.subplots(figsize=(10, 6))
    for s in sectors:
        d = sector_norm[sector_norm["Sector"] == s]
        ax.plot(d["Date"], d["norm_price"], label=s, color=colors[s], lw=1.8)
    ax.axhline(100, color="grey", ls="--", lw=0.8)
    ax.set_title("Sector average normalized price (rebased to 100 at 2023-01-02)")
    ax.set_ylabel("Index (100 = start)")
    ax.legend(title="Sector")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "sector_normalized_price.png", dpi=120)
    plt.close(fig)

    # --- 2. Sector cumulative return bar -----------------------------------
    r = returns.sort_values("avg_cumulative_return_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(r["Sector"], r["avg_cumulative_return_pct"],
                   color=[colors[s] for s in r["Sector"]])
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.set_title("Average cumulative return by sector (2023-01 → 2025-12)")
    ax.set_xlabel("Cumulative return (%)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "sector_returns_bar.png", dpi=120)
    plt.close(fig)

    # --- 3. Risk vs return scatter -----------------------------------------
    rr = returns.merge(vol, on="Sector")
    fig, ax = plt.subplots(figsize=(8, 6))
    for _, row in rr.iterrows():
        ax.scatter(row["annualized_volatility_pct"],
                   row["avg_cumulative_return_pct"],
                   s=160, color=colors[row["Sector"]], edgecolor="black", zorder=3)
        ax.annotate(row["Sector"],
                    (row["annualized_volatility_pct"], row["avg_cumulative_return_pct"]),
                    textcoords="offset points", xytext=(8, 4), fontsize=10)
    ax.set_title("Risk vs return by sector")
    ax.set_xlabel("Annualized volatility (%)  —  risk →")
    ax.set_ylabel("Avg cumulative return (%)  —  reward →")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "risk_return_scatter.png", dpi=120)
    plt.close(fig)

    # --- 4. Correlation heatmap --------------------------------------------
    mat = corr.pivot(index="sector_a", columns="sector_b", values="corr")
    mat = mat.loc[sectors, sectors]
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(mat.values, cmap="RdYlGn_r", vmin=0, vmax=1)
    ax.set_xticks(range(len(sectors)), sectors, rotation=45, ha="right")
    ax.set_yticks(range(len(sectors)), sectors)
    for i in range(len(sectors)):
        for j in range(len(sectors)):
            ax.text(j, i, f"{mat.values[i, j]:.2f}", ha="center", va="center",
                    color="black", fontsize=9)
    ax.set_title("Monthly-return correlation between sectors")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Pearson correlation")
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "sector_correlation_heatmap.png", dpi=120)
    plt.close(fig)

    print("Saved 4 preview charts to", PREVIEW_DIR)
    for p in sorted(PREVIEW_DIR.glob("*.png")):
        print("  -", p.name)


if __name__ == "__main__":
    main()
