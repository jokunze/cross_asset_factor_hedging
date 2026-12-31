# Factor exposures

Daily data through 2026-12-28. Written by `src/exposures.py`; run it again instead of editing this file. These results describe the past and are not used directly for hedging.

## Exposure of each instrument

Average return in percent when a driver moves by one standard deviation, full history. (n.s.) = not statistically significant (|t| < 2, Newey-West errors with 5 lags). R2 is the share of the instrument's variance that the three drivers explain. It is flattered for series that are themselves PCA inputs.

| Instrument | In PCA | PC1 | PC2 | PC3 | R2 |
| --- | --- | --- | --- | --- | --- |
| SPY | yes | +1.05 | +0.05 | -0.09 | 0.96 |
| QQQ | yes | +1.17 | +0.09 | -0.48 | 0.93 |
| IWM | yes | +1.26 | +0.06 | +0.02 (n.s.) | 0.82 |
| XLF | yes | +1.20 | -0.12 | +0.26 | 0.81 |
| XLK | yes | +1.24 | +0.09 | -0.54 | 0.91 |
| XLE | yes | +1.21 | -0.19 | +0.72 | 0.69 |
| XLU | yes | +0.63 | +0.27 | +0.55 | 0.65 |
| EFA | yes | +1.04 | +0.07 | +0.04 | 0.82 |
| EEM | yes | +1.16 | +0.08 | -0.16 | 0.73 |
| SHY | yes | -0.01 | +0.07 | +0.00 | 0.66 |
| IEF | yes | -0.13 | +0.38 | -0.01 | 0.95 |
| TLT | yes | -0.32 | +0.80 | -0.08 | 0.85 |
| LQD | yes | +0.08 | +0.42 | +0.01 (n.s.) | 0.81 |
| HYG | yes | +0.41 | +0.14 | +0.07 | 0.74 |
| JNK | no | +0.41 | +0.14 | +0.07 | 0.72 |
| ES=F | no | +1.05 | +0.04 | -0.09 | 0.95 |
| NQ=F | no | +1.16 | +0.10 | -0.48 | 0.93 |
| ZN=F | no | -0.09 | +0.30 | +0.00 (n.s.) | 0.85 |
| ZB=F | no | -0.20 | +0.55 | -0.04 | 0.81 |
| CDX_PROXY_FIXED | no | +0.47 | -0.05 | +0.08 | 0.75 |

![Beta heatmap](figures/beta_heatmap.png)

## The $10M book, by holding

Dollar gain or loss when a driver moves up by one standard deviation, full history. Weights are held constant, as if rebalanced daily.

| Holding | Position ($) | PC1 | PC2 | PC3 |
| --- | --- | --- | --- | --- |
| SPY | 2,000,000 | +21,062 | +922 | -1,801 |
| IWM | 1,000,000 | +12,641 | +638 | +225 |
| EFA | 1,000,000 | +10,449 | +686 | +369 |
| LQD | 3,000,000 | +2,528 | +12,600 | +308 |
| HYG | 2,000,000 | +8,224 | +2,853 | +1,442 |
| TLT | 1,000,000 | -3,182 | +7,969 | -787 |
| **Book** | 10,000,000 | +51,722 | +25,668 | -244 |

## Where the book's risk comes from

The latest two years use their own PCA, so the size of a one-standard-deviation move differs between the columns. Unexplained risk is what the three drivers miss, including links between the holdings' leftover returns.

| Measure | Full history (from 2010-01-05) | Latest two years (from 2024-12-23) |
| --- | --- | --- |
| PC1 exposure ($) | +51,722 | +56,198 |
| PC2 exposure ($) | +25,668 | +10,563 |
| PC3 exposure ($) | -244 | +241 |
| Daily volatility ($) | 58,589 | 57,729 |
| Risk from: PC1 Risk-on/off | 77.9% | 94.8% |
| Risk from: PC2 Interest rates | 19.2% | 3.3% |
| Risk from: PC3 Sector rotation | 0.0% | 0.0% |
| Risk from: Unexplained | 2.9% | 1.9% |

### Direct check with SPY and IEF

Components can change meaning between periods, which moves risk from one to another. This table regresses the book on SPY and IEF instead: the dollar effect of a one-standard-deviation rise in one, holding the other constant.

| Measure | Full history (from 2010-01-05) | Latest two years (from 2024-12-23) |
| --- | --- | --- |
| Typical SPY move ($) | +57,126 | +52,009 |
| Typical IEF move ($) | +21,737 | +21,860 |
| R2 | 0.91 | 0.94 |
