"""
run_pipeline.py
---------------
ONE command to run the whole thing end to end:

    python run_pipeline.py

It executes the four steps in order and prints a final summary:
    collect  -> data/nse_raw.csv
    clean    -> data/nse_clean.csv
    analyze  -> outputs/*.csv
    insights -> outputs/INSIGHTS.md

By default it re-downloads fresh data. Pass --skip-collect to reuse an existing
data/nse_raw.csv (handy for iterating on the analysis without hitting Yahoo).
"""

import argparse
import sys
import time

# Make "src" importable whether run from repo root or elsewhere.
sys.path.insert(0, "src")

import config          # noqa: E402
import collect as collect_mod   # noqa: E402
import clean as clean_mod       # noqa: E402
import analyze as analyze_mod   # noqa: E402
import insights as insights_mod  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Run the NSE sector pipeline.")
    parser.add_argument("--skip-collect", action="store_true",
                        help="reuse existing data/nse_raw.csv instead of "
                             "re-downloading")
    args = parser.parse_args()

    t0 = time.time()
    config.ensure_dirs()

    # ----- STEP 1: collect --------------------------------------------------
    failed_tickers = []
    if args.skip_collect and config.RAW_CSV.exists():
        print(f"[collect] --skip-collect set; reusing {config.RAW_CSV}")
        import pandas as pd
        raw = pd.read_csv(config.RAW_CSV)
        # Infer which of the expected tickers are missing from the cached file.
        present = set(raw["Ticker"].unique())
        failed_tickers = [t for t in config.ALL_TICKERS if t not in present]
    else:
        raw = collect_mod.collect()
        present = set(raw["Ticker"].unique())
        failed_tickers = [t for t in config.ALL_TICKERS if t not in present]

    # ----- STEP 2: clean ----------------------------------------------------
    clean_df = clean_mod.clean(raw)

    # ----- STEP 3: analyze --------------------------------------------------
    results = analyze_mod.analyze()

    # ----- STEP 4: insights -------------------------------------------------
    insights_mod.build_insights(failed_tickers=failed_tickers)

    # ----- FINAL SUMMARY ----------------------------------------------------
    sr = results["sector_returns"]
    sv = results["sector_volatility"]
    corr = results["sector_correlation"]
    tb = results["top_bottom"]

    off = corr[corr["sector_a"] < corr["sector_b"]]
    low = off.loc[off["corr"].idxmin()]
    best_sector = sr.iloc[0]
    calmest = sv.sort_values("annualized_volatility_pct").iloc[0]
    overall_best = tb.loc[tb["cumulative_return_pct"].idxmax()]

    print("\n" + "#" * 58)
    print("# FINAL PIPELINE SUMMARY")
    print("#" * 58)
    print(f"Rows collected (raw)      : {len(raw):,}")
    print(f"Rows after cleaning       : {len(clean_df):,}")
    print(f"Tickers succeeded         : "
          f"{len(config.ALL_TICKERS) - len(failed_tickers)}/{len(config.ALL_TICKERS)}")
    print(f"Tickers FAILED            : "
          f"{', '.join(failed_tickers) if failed_tickers else 'none'}")
    print("-" * 58)
    print("Headline numbers (4 analyses):")
    print(f"  1. Top sector by return : {best_sector['Sector']} "
          f"({best_sector['avg_cumulative_return_pct']:.2f}% avg cumulative)")
    print(f"  2. Lowest-risk sector   : {calmest['Sector']} "
          f"({calmest['annualized_volatility_pct']:.2f}% annualized vol)")
    print(f"  3. Most-diversifying pair: {low['sector_a']} + {low['sector_b']} "
          f"(corr {low['corr']:.3f})")
    print(f"  4. Best single stock    : {overall_best['Ticker']} "
          f"({overall_best['cumulative_return_pct']:.2f}%, "
          f"{overall_best['Sector']})")
    print("-" * 58)
    print("Outputs written:")
    for p in [config.RAW_CSV, config.CLEAN_CSV, config.SECTOR_RETURNS_CSV,
              config.SECTOR_VOLATILITY_CSV, config.SECTOR_CORRELATION_CSV,
              config.TOP_BOTTOM_CSV, config.INSIGHTS_MD]:
        print(f"  - {p}")
    print(f"\nDone in {time.time() - t0:.1f}s")
    print("#" * 58)


if __name__ == "__main__":
    main()
