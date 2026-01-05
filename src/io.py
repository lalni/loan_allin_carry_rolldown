from __future__ import annotations

import pandas as pd
import numpy as np
from typing import List, Tuple, Dict

def _parse_tenor_to_years(tenor: str) -> float:
    tenor = str(tenor).strip().upper()
    if tenor.endswith("Y"):
        return float(tenor[:-1])
    if tenor.endswith("M"):
        return float(tenor[:-1]) / 12.0
    if tenor.endswith("W"):
        return float(tenor[:-1]) / 52.0
    if tenor.endswith("D"):
        return float(tenor[:-1]) / 365.0
    raise ValueError(f"Unrecognized tenor: {tenor}")

def load_sofr_curve(sofr_csv_path: str) -> pd.DataFrame:
    """
    Load SOFR curve history.

    Expected sofUS.csv layout (no header): columns include:
      col1 = date, col2 = rate (%), col6 = tenor label (e.g., '3Y','4Y')
    Returns a wide DataFrame: index=date, columns=tenor_years (float), values=rate_pct
    """
    df = pd.read_csv(sofr_csv_path, header=None)
    df = df.rename(columns={1: "date", 2: "rate_pct", 6: "tenor"})
    df["date"] = pd.to_datetime(df["date"])
    df["tenor_years"] = df["tenor"].map(_parse_tenor_to_years)
    df["rate_pct"] = pd.to_numeric(df["rate_pct"], errors="coerce")
    wide = df.pivot_table(index="date", columns="tenor_years", values="rate_pct", aggfunc="last").sort_index()
    return wide

def load_discounted_spreads(benchmark_csv_path: str) -> pd.DataFrame:
    """
    Load LCD discounted spread history.

    Expected benchmark.csv layout (no header):
      col2 = bucket/group (e.g., 'BB Loans', 'B Loans', 'CCC Only')
      col3 = measure (e.g., '3 Year Discounted Spread', '4 Year Discounted Spread')
      col10 = observation date
      col11 = value (bp)
    Returns a long DataFrame with columns:
      date, bucket, measure, tenor_years, spread_bp
    """
    df = pd.read_csv(benchmark_csv_path, header=None, low_memory=False)
    df = df.rename(columns={2: "bucket", 3: "measure", 4: "tenor_label", 10: "date", 11: "spread_bp"})
    df["date"] = pd.to_datetime(df["date"])
    df["bucket"] = df["bucket"].astype(str)
    df["measure"] = df["measure"].astype(str)
    df["tenor_label"] = df["tenor_label"].astype(str)
    df["spread_bp"] = pd.to_numeric(df["spread_bp"], errors="coerce")

    # Identify tenor (3Y or 4Y) from measure if possible, otherwise use tenor_label.
    def infer_tenor_years(row) -> float:
        m = row["measure"].upper()
        if "3 YEAR" in m or row["tenor_label"].upper() == "3Y":
            return 3.0
        if "4 YEAR" in m or row["tenor_label"].upper() == "4Y":
            return 4.0
        # fall back: only accept patterns like '5Y', '7.5Y' (avoid 'Maturity')
        import re
        tl = str(row["tenor_label"]).upper().strip()
        m2 = re.fullmatch(r"(\d+(?:\.\d+)?)Y", tl)
        if m2:
            return float(m2.group(1))
        return np.nan

    df["tenor_years"] = df.apply(infer_tenor_years, axis=1)

    keep = df["measure"].str.contains("Discounted Spread", case=False, regex=False) & df["tenor_years"].isin([3.0, 4.0])
    df = df.loc[keep, ["date", "bucket", "measure", "tenor_years", "spread_bp"]].dropna(subset=["spread_bp"])
    return df

def build_spread_wide(discounted_spreads_long: pd.DataFrame, buckets: List[str]) -> pd.DataFrame:
    df = discounted_spreads_long.copy()
    df = df[df["bucket"].isin(buckets)]
    wide = df.pivot_table(index="date", columns=["bucket", "tenor_years"], values="spread_bp", aggfunc="last").sort_index()
    return wide
