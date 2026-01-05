from __future__ import annotations

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Optional, List

def _heatmap(df: pd.DataFrame, title: str, path: str, fmt: str="{:.2f}"):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    data = df.values.astype(float)

    im = ax.imshow(data, aspect="auto")
    ax.set_xticks(range(df.shape[1]))
    ax.set_xticklabels([str(c) for c in df.columns])
    ax.set_yticks(range(df.shape[0]))
    ax.set_yticklabels([str(i) for i in df.index])
    ax.set_title(title)

    for i in range(df.shape[0]):
        for j in range(df.shape[1]):
            val = data[i, j]
            if np.isfinite(val):
                ax.text(j, i, fmt.format(val), ha="center", va="center", fontsize=9)

    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)

def plot_latest_heatmaps(all_in_pct: pd.DataFrame, carry_1y: pd.DataFrame, out_dir: str):
    latest = all_in_pct.dropna(how="all").index.max()
    latest_allin = all_in_pct.loc[latest]
    latest_carry = carry_1y.loc[latest]

    allin_mat = latest_allin.unstack(level="tenor_years")
    carry_mat = latest_carry.unstack(level="tenor_years")

    _heatmap(allin_mat, f"All-in Yield (%) - Latest {latest.date().isoformat()}", f"{out_dir}/allin_latest_heatmap.png")
    _heatmap(carry_mat, f"Carry over 1Y (pct-pts) - Latest {latest.date().isoformat()}", f"{out_dir}/carry_1y_latest_heatmap.png")

def plot_rolldown_latest(rolldown_long: pd.DataFrame, out_dir: str):
    if rolldown_long.empty:
        return
    latest = pd.to_datetime(rolldown_long["date"]).max()
    d = rolldown_long[pd.to_datetime(rolldown_long["date"]) == latest].copy()
    d = d.sort_values("bucket")

    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(d))
    ax.bar(x - 0.2, d["rates_pickup_bp"], width=0.2, label="Rates pickup (bp)")
    ax.bar(x, d["credit_pickup_bp"], width=0.2, label="Credit pickup (bp)")
    ax.bar(x + 0.2, d["total_pickup_bp"], width=0.2, label="Total pickup (bp)")
    ax.set_xticks(x)
    ax.set_xticklabels(d["bucket"], rotation=25, ha="right")
    ax.set_title(f"Roll-down pickup (4Y→3Y, static curve) - {latest.date().isoformat()}")
    ax.axhline(0, linewidth=1)
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{out_dir}/rolldown_pickup_latest.png", dpi=160)
    plt.close(fig)

def plot_allin_timeseries(all_in_pct: pd.DataFrame, out_dir: str, buckets: List[str]):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for b in buckets:
        col = (b, 4.0)
        if col in all_in_pct.columns:
            ax.plot(all_in_pct.index, all_in_pct[col], label=f"{b} (4Y)")
    ax.set_title("All-in Yield (%) over time (4Y)")
    ax.legend(ncol=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(f"{out_dir}/allin_timeseries.png", dpi=160)
    plt.close(fig)

def plot_drawdown_proxy(drawdown_df: pd.DataFrame, out_dir: str):
    if drawdown_df.empty:
        return
    d = drawdown_df[drawdown_df["tenor_years"] == 4.0].copy()
    if d.empty:
        d = drawdown_df.copy()
    d = d.sort_values("max_peak_to_trough_widen_bp", ascending=False)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(d["bucket"], d["max_peak_to_trough_widen_bp"])
    ax.set_title("Drawdown proxy: Max peak-to-trough spread widening (bp)")
    ax.set_ylabel("bp")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(f"{out_dir}/drawdown_proxy.png", dpi=160)
    plt.close(fig)
