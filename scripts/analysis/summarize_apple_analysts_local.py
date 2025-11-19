#!/usr/bin/env python3
"""
Aggregate AAPL 2025 extractions: ratios, firm/analyst counts, and quick summaries.

Usage:
  python summarize_apple_2025_local.py \
    --in_csv "/Users/joshuata/Desktop/ECON-RESEARCH-LLM/outputs/aapl_mixed_2025_extracted.csv" \
    --out_dir "/Users/joshuata/Desktop/ECON-RESEARCH-LLM/outputs"
"""

import os, argparse
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

def up_down_ratio(base, bull, bear):
    try:
        if pd.notna(base) and pd.notna(bull) and pd.notna(bear) and (base - bear) > 0:
            return (bull - base) / (base - bear)
    except:
        pass
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_csv", required=True)
    ap.add_argument("--out_dir", required=True)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    df = pd.read_csv(args.in_csv)
    df["report_date"] = pd.to_datetime(df["report_date"])

    # Ratios
    df["up_down_ratio"] = df.apply(
        lambda r: up_down_ratio(r["base_price_target"], r["bull_price_target"], r["bear_price_target"]), axis=1
    )

    # Lowest:Mean (base)
    base = df["base_price_target"].dropna()
    lowest = base.min() if not base.empty else None
    mean_base = base.mean() if not base.empty else None
    lowest_to_mean = (lowest/mean_base) if (lowest and mean_base and mean_base>0) else None

    # Firm frequency & rating mix
    firm_counts = df.groupby("firm", dropna=False).size().reset_index(name="num_reports").sort_values("num_reports", ascending=False)
    rating_counts = df.groupby("rating", dropna=False).size().reset_index(name="num_reports").sort_values("num_reports", ascending=False)

    # Save summary tables
    firm_csv = os.path.join(args.out_dir, "aapl_2025_firm_counts.csv")
    rating_csv = os.path.join(args.out_dir, "aapl_2025_rating_counts.csv")
    firm_counts.to_csv(firm_csv, index=False)
    rating_counts.to_csv(rating_csv, index=False)

    # Plot rating distribution
    plt.figure(figsize=(7,4))
    rating_counts.plot(kind="bar", x="rating", y="num_reports", legend=False, ax=plt.gca())
    plt.title("AAPL 2025 – Rating Distribution (All Contributors)")
    plt.ylabel("# reports")
    plt.tight_layout()
    ratings_png = os.path.join(args.out_dir, "aapl_2025_ratings.png")
    plt.savefig(ratings_png, dpi=160)

    # Overall metrics JSON-ish print
    metrics = {
        "n_reports": int(len(df)),
        "n_with_all_three_targets": int(((~df.base_price_target.isna()) & (~df.bull_price_target.isna()) & (~df.bear_price_target.isna())).sum()),
        "up_down_ratio_median": float(df["up_down_ratio"].dropna().median()) if df["up_down_ratio"].notna().any() else None,
        "up_down_ratio_mean": float(df["up_down_ratio"].dropna().mean()) if df["up_down_ratio"].notna().any() else None,
        "lowest_to_mean_base": float(lowest_to_mean) if lowest_to_mean else None,
        "lowest_base_target": float(lowest) if lowest else None,
        "mean_base_target": float(mean_base) if mean_base else None,
    }

    metrics_csv = os.path.join(args.out_dir, "aapl_2025_metrics.csv")
    pd.DataFrame([metrics]).to_csv(metrics_csv, index=False)

    print("Wrote:", firm_csv)
    print("Wrote:", rating_csv)
    print("Wrote:", ratings_png)
    print("Wrote:", metrics_csv)

if __name__ == "__main__":
    main()
