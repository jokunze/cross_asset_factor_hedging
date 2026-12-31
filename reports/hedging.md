# Hedges for the sample book

Sized and measured on 2024-12-23 to 2026-12-28. Written by `src/hedging.py`; run it again instead of editing this file.

**These results are in-sample:** the same two years were used to size the hedges and to measure them, before trading costs. They are an upper limit, not a forecast. The walk-forward backtest is the fair test.

## Results

"Left" columns show the dollar effect of a one-standard-deviation rise that remains after hedging.

| Hedge | Daily volatility ($) | Variance removed | PC1 left ($) | PC2 left ($) | PC3 left ($) | SPY move left ($) | IEF move left ($) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Unhedged | 57,729 | 0.0% | +56,198 | +10,563 | +241 | +52,009 | +21,860 |
| Simple (ES only) | 26,101 | 79.6% | +7,239 | +22,049 | +2,263 | +631 | +21,960 |
| Factor-neutral | 15,917 | 92.4% | +813 | +752 | +3,783 | -1,395 | -424 |
| Minimum-variance | 15,477 | 92.8% | +3,046 | +3,064 | +3,618 | +370 | +2,309 |
| Factor-neutral + CDX proxy | 14,428 | 93.8% | +735 | +742 | +3,001 | -1,225 | -169 |
| Minimum-variance + CDX proxy | 12,596 | 95.2% | +2,004 | +2,365 | +1,302 | +248 | +2,240 |

![Volatility](figures/hedge_volatility.png)

## Positions in dollars

Negative means sold short. One dollar of the CDX proxy is one dollar of HYG held against 0.5 dollars of IEF sold short.

| Hedge | ES=F | ZN=F | ZB=F | CDX_PROXY_FIXED |
| --- | --- | --- | --- | --- |
| Simple (ES only) | -4,745,131 |  |  |  |
| Factor-neutral | -4,956,897 | -1,350,437 | -3,552,630 |  |
| Minimum-variance | -4,813,282 | -1,913,646 | -2,714,145 |  |
| Factor-neutral + CDX proxy | -4,509,239 | -1,505,605 | -3,650,135 | -1,959,938 |
| Minimum-variance + CDX proxy | -3,486,129 | -2,958,230 | -2,877,381 | -6,147,592 |

## Positions in futures contracts

Rounded, at the last raw price: ES=F 7,480.25 x $50, ZN=F 105.86 x $1,000, ZB=F 105.69 x $1,000.

| Hedge | ES=F | ZN=F | ZB=F |
| --- | --- | --- | --- |
| Simple (ES only) | -13 |  |  |
| Factor-neutral | -13 | -13 | -34 |
| Minimum-variance | -13 | -18 | -26 |
| Factor-neutral + CDX proxy | -12 | -14 | -35 |
| Minimum-variance + CDX proxy | -9 | -28 | -27 |

## Limitation of the CDX proxy

The proxy is built from HYG, which the book also holds. Selling it partly just cancels that position, so the "+ CDX proxy" versions look better than a real CDX hedge would. The futures-only versions are the headline results.
