# Loan All-in Yield, Carry & Roll-down Map (Version B)

This repo builds a **client-friendly "total return map"** for leveraged loans using only two input files:

- `sofrUS.csv` : USD SOFR curve history (multiple tenors per date)
- `benchmark.csv` : LCD discounted spreads (e.g., `3 Year Discounted Spread`, `4 Year Discounted Spread`)

## outputs

- `outputs/latest_snapshot.csv` : latest date snapshot (all-in yield, carry, roll-down pickup)
- `outputs/time_series_allin.csv` : all-in yields over time (3Y and 4Y)
- `outputs/rolldown_decomp.csv` : rates vs credit roll-down pickup (4Y→3Y)
- `outputs/drawdown_proxy.csv` : spread-stress proxies (max widening measures)
- Plots (PNG):
  - `allin_latest_heatmap.png`
  - `carry_1y_latest_heatmap.png`
  - `rolldown_pickup_latest.png`
  - `allin_timeseries.png`
  - `drawdown_proxy.png`

## Methodology (Version B)

### 1) Inputs and target buckets

rating buckets available in `benchmark.csv`:

- `BB Loans`
- `B Loans`
- `CCC Only`
- `All Loans` (optional)

For each bucket, use:
- **3Y Discounted Spread** (bp)
- **4Y Discounted Spread** (bp)

From `sofrUS.csv`, use:
- **SOFR 3Y** and **SOFR 4Y** (percent)

### 2) All-in yield (gross carry proxy)

For each bucket and tenor (3Y, 4Y):

**Date alignment:** benchmark dates are kept as-is; SOFR is **forward-filled to the most recent available prior date** (no look-ahead) so holidays/missing SOFR prints do not drop observations.



\[
\text{AllInYield}_{t,m} \approx \text{SOFR}_{t,m} + \frac{\text{DiscountedSpread}_{t,m}}{100}
\]

- SOFR is in **percent** (e.g., 3.65%)
- Spread is in **bp** (e.g., 255bp = 2.55%)

This is a **proxy** (not a security-specific YTM), but it is highly useful for **relative comparison** across buckets and time.

### 3) Carry over a holding horizon

For a holding horizon `h` in years (default: 3M=0.25y, 6M=0.5y, 1Y=1y):

\[
\text{Carry}_{t,m}(h) \approx \text{AllInYield}_{t,m} \times h
\]

Report:
- 1Y carry (%)
- (optionally) 3M/6M carry in the CSV

### 4) Roll-down pickup (4Y → 3Y), decomposed into rates and credit

Assume the **curve shapes do not move** (no parallel shifts, no twist), and only time passes.
A 4Y position becomes a 3Y position after ~1 year.

Define **roll-down pickup** as the yield difference between the 4Y point and the 3Y point:

\[
\text{Pickup}^{total}_t = (y^{4Y}_t - y^{3Y}_t)
\]

where:

\[
y^{m}_t = \text{SOFR}_{t,m} + \frac{\text{Spread}_{t,m}}{100}
\]

Decomposition:

- Rates pickup (bp): \(100 \cdot (SOFR_{t,4Y} - SOFR_{t,3Y})\)
- Credit pickup (bp): \(Spread_{t,4Y} - Spread_{t,3Y}\)
- Total pickup (bp): sum of the two

**Interpretation**
- Positive pickup => curve is upward-sloping (favorable roll-down under static curves).
- If you want a rough **price gain** approximation, provide an optional duration assumption:
  \[
  \text{RollDownPriceGain}(\%) \approx D \cdot \frac{\text{Pickup}^{total}(bp)}{100}
  \]
  where `D` is an assumed modified duration (default 2.0). This is only a proxy.

### 5) Drawdown proxy (spread stress, not price)

Compute stress proxies using spread history:
- `max_1m_widen_bp`: worst 1-step widening (month-over-month)
- `max_peak_to_trough_widen_bp`: maximum widening from a running trough

These are **spread-based risk proxies**, not realized price drawdowns.

## Important caveats

- The benchmark series are **index/benchmark discounted spreads**, not security-level YTM.
- Roll-down is reported as **yield pickup (bp)** under a static-curve assumption.
- Any price-return conversion uses a **simple duration assumption**; treat as indicative only.
