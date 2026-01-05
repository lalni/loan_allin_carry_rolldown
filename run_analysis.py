from __future__ import annotations

import argparse
import os
import json
import pandas as pd

from src.io import load_sofr_curve, load_discounted_spreads, build_spread_wide
from src.features import compute_all_in_yield, compute_carry, compute_rolldown_pickup_bp, compute_drawdown_proxy
from src.plotting import plot_latest_heatmaps, plot_rolldown_latest, plot_allin_timeseries, plot_drawdown_proxy

def main():
    ap = argparse.ArgumentParser(description="Loan all-in yield/carry/roll-down map (Version B).")
    ap.add_argument("--sofr", required=True, help="Path to sofrUS.csv")
    ap.add_argument("--benchmark", required=True, help="Path to benchmark.csv")
    ap.add_argument("--out", required=True, help="Output folder")
    ap.add_argument("--buckets", default="BB Loans,B Loans,CCC Only,All Loans", help="Comma-separated buckets to include")
    ap.add_argument("--duration", type=float, default=2.0, help="Duration assumption for roll-down price gain proxy")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)

    buckets = [b.strip() for b in args.buckets.split(",") if b.strip()]

    # Load
    sofr = load_sofr_curve(args.sofr)
    spreads_long = load_discounted_spreads(args.benchmark)
    spreads_wide = build_spread_wide(spreads_long, buckets=buckets)

    # Features
    all_in = compute_all_in_yield(sofr, spreads_wide, buckets=buckets, tenors_years=[3.0, 4.0])
    carry_1y = compute_carry(all_in, horizon_years=1.0)

    rolldown = compute_rolldown_pickup_bp(sofr, spreads_wide, buckets=buckets, from_tenor=4.0, to_tenor=3.0)
    # add price gain proxy (%)
    if not rolldown.empty:
        rolldown["duration_assumption"] = args.duration
        rolldown["rolldown_price_gain_pct_proxy"] = args.duration * rolldown["total_pickup_bp"] / 100.0

    drawdown = compute_drawdown_proxy(spreads_wide, buckets=buckets, tenors_years=[3.0, 4.0])

    # Outputs
    latest = all_in.dropna(how="all").index.max()
    latest_allin = all_in.loc[latest].unstack(level="tenor_years").reset_index().rename(columns={"index":"bucket"})
    latest_allin.columns.name = None
    latest_allin = latest_allin.rename(columns={3.0:"all_in_3y_pct", 4.0:"all_in_4y_pct"})

    latest_carry = carry_1y.loc[latest].unstack(level="tenor_years").reset_index().rename(columns={"index":"bucket"})
    latest_carry.columns.name = None
    latest_carry = latest_carry.rename(columns={3.0:"carry_1y_3y_pctpt", 4.0:"carry_1y_4y_pctpt"})

    latest_rolldown = pd.DataFrame()
    if not rolldown.empty:
        latest_rolldown = rolldown[pd.to_datetime(rolldown["date"]) == pd.to_datetime(latest)].copy()
        latest_rolldown = latest_rolldown[["bucket","rates_pickup_bp","credit_pickup_bp","total_pickup_bp","rolldown_price_gain_pct_proxy","duration_assumption"]]

    latest_snapshot = latest_allin.merge(latest_carry, on="bucket", how="outer")
    if not latest_rolldown.empty:
        latest_snapshot = latest_snapshot.merge(latest_rolldown, on="bucket", how="left")
    latest_snapshot.insert(0, "asof_date", latest.date().isoformat())
    latest_snapshot.to_csv(os.path.join(args.out, "latest_snapshot.csv"), index=False)

    # Time series outputs (tidy)
    ts_allin = all_in.stack(["bucket","tenor_years"]).rename("all_in_pct").reset_index()
    ts_allin.to_csv(os.path.join(args.out, "time_series_allin.csv"), index=False)

    rolldown.to_csv(os.path.join(args.out, "rolldown_decomp.csv"), index=False)
    drawdown.to_csv(os.path.join(args.out, "drawdown_proxy.csv"), index=False)

    # plots
    plot_latest_heatmaps(all_in, carry_1y, args.out)
    plot_rolldown_latest(rolldown, args.out)
    plot_allin_timeseries(all_in, args.out, buckets=buckets)
    plot_drawdown_proxy(drawdown, args.out)

    meta = {
        "asof_date": latest.date().isoformat(),
        "buckets": buckets,
        "tenors_years": [3.0, 4.0],
        "duration_assumption": args.duration,
        "n_dates_allin": int(all_in.shape[0]),
        "n_rolldown_rows": int(rolldown.shape[0]),
    }
    with open(os.path.join(args.out, "run_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print("Done. Outputs written to:", args.out)

if __name__ == "__main__":
    main()
