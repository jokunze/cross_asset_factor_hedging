# Shared risk drivers

Daily data, 2010-01-05 to 2026-12-28, 15 series. Written by `src/factors.py`; run it again instead of editing this file. The full-history results describe the data and are not used for hedging.

## How many drivers

3 components pass the 80% target.

| Component | Share | Cumulative |
| --- | --- | --- |
| PC1 | 54.0% | 54.0% |
| PC2 | 21.1% | 75.1% |
| PC3 | 5.4% | 80.5% |
| PC4 | 3.9% | 84.4% |
| PC5 | 3.3% | 87.8% |
| PC6 | 2.6% | 90.4% |

![Variance explained](figures/variance_explained.png)

## What they are

![Loadings](figures/loadings.png)

Correlation of each component with familiar market moves. SPY, VIX, XLU and QQQ are also PCA inputs, so their correlations are high partly by construction.

| Correlation with | PC1 | PC2 | PC3 |
| --- | --- | --- | --- |
| SPY | +0.98 | +0.04 | -0.08 |
| 10Y yield | +0.29 | -0.90 | +0.04 |
| 2s10s slope | +0.21 | -0.37 | +0.12 |
| CDX proxy | +0.85 | -0.09 | +0.14 |
| VIX | -0.84 | -0.01 | +0.14 |
| XLU minus QQQ | -0.41 | +0.14 | +0.79 |

## Check against Ken French factors

Regressions through 2026-10-30, Newey-West errors with 5 lags. The six factors are the market, size, value, profitability, investment and momentum.

| Component | R2, market only | Market t-stat | R2, all six factors |
| --- | --- | --- | --- |
| PC1 | 0.95 | 82.3 | 0.97 |
| PC2 | 0.00 | 1.5 | 0.06 |
| PC3 | 0.01 | -1.4 | 0.46 |

## Stability

PCA refitted each month on the past 2 years (180 windows).

| Component | Median similarity | Lowest | Lowest in window ending |
| --- | --- | --- | --- |
| PC1 Risk-on/off | 0.97 | 0.88 | 2024-07-31 |
| PC2 Interest rates | 0.96 | 0.87 | 2025-03-31 |
| PC3 Sector rotation | 0.77 | 0.02 | 2018-10-31 |

Components needed to reach the target: 2 in 30 windows, 3 in 108 windows, 4 in 42 windows.

![Stability](figures/stability.png)
