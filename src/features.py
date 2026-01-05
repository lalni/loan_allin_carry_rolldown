from __future__ import annotations

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple

def compute_all_in_yield(
    sofr_wide: pd.DataFrame,
    spread_wide: pd.DataFrame,
    buckets: List[str],
    tenors_years: List[float] = [3.0, 4.0],
) -> pd.DataFrame:
    missing = [t for t in tenors_years if t not in sofr_wide.columns]
    if missing:
        raise ValueError(f"Missing SOFR tenors in curve: {missing}. Available: {sorted(list(sofr_wide.columns))[:15]} ...")

    idx = spread_wide.index
    sofr = sofr_wide.sort_index().reindex(idx, method="ffill")[tenors_years]
    out = pd.DataFrame(index=idx)

    for b in buckets:
        for t in tenors_years:
            col = (b, t)
            if col not in spread_wide.columns:
                out[(b, t)] = np.nan
                continue
            out[(b, t)] = sofr[t] + spread_wide[col] / 100.0

    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["bucket", "tenor_years"])
    return out.sort_index()

def compute_carry(all_in_pct: pd.DataFrame, horizon_years: float) -> pd.DataFrame:
    return all_in_pct * float(horizon_years)

def compute_rolldown_pickup_bp(
    sofr_wide: pd.DataFrame,
    spread_wide: pd.DataFrame,
    buckets: List[str],
    from_tenor: float = 4.0,
    to_tenor: float = 3.0,
) -> pd.DataFrame:
    idx = spread_wide.index
    sofr = sofr_wide.sort_index().reindex(idx, method="ffill")[[from_tenor, to_tenor]]

    rows = []
    for b in buckets:
        s_from = spread_wide.get((b, from_tenor))
        s_to = spread_wide.get((b, to_tenor))
        if s_from is None or s_to is None:
            continue
        df_b = pd.DataFrame(index=idx)
        df_b["bucket"] = b
        df_b["rates_pickup_bp"] = (sofr[from_tenor] - sofr[to_tenor]) * 100.0
        df_b["credit_pickup_bp"] = (s_from.loc[idx] - s_to.loc[idx])
        df_b["total_pickup_bp"] = df_b["rates_pickup_bp"] + df_b["credit_pickup_bp"]
        rows.append(df_b.reset_index().rename(columns={"index":"date"}))

    out = pd.concat(rows, ignore_index=True).sort_values(["bucket","date"])
    return out

def compute_drawdown_proxy(spread_wide: pd.DataFrame, buckets: List[str], tenors_years: List[float] = [3.0,4.0]) -> pd.DataFrame:
    out_rows = []
    for b in buckets:
        for t in tenors_years:
            col = (b, t)
            if col not in spread_wide.columns:
                continue
            s = spread_wide[col].dropna().sort_index()
            if len(s) < 10:
                continue
            one_step = s.diff()
            max_1step = one_step.max()
            running_min = s.cummin()
            peak_to_trough = (s - running_min).max()
            out_rows.append({
                "bucket": b,
                "tenor_years": t,
                "max_1step_widen_bp": float(max_1step),
                "max_peak_to_trough_widen_bp": float(peak_to_trough),
                "start_date": s.index.min().date().isoformat(),
                "end_date": s.index.max().date().isoformat(),
                "n_obs": int(s.shape[0]),
            })
    return pd.DataFrame(out_rows).sort_values(["bucket","tenor_years"])
