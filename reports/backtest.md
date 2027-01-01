# Walk-forward backtest

Daily results from 2012-02-01 to 2026-12-28, 179 monthly resizes. Written by `src/backtest.py`; run it again instead of editing this file.

Every hedge is sized on the past two years only and held for the next month, so these results are out of sample. They are after trading costs, which are assumptions: 0.5 bp for futures and 2.0 bp for ETFs, including a quarterly roll of the futures.

## Risk removed

| Hedge | Variance removed | 95% range | Daily volatility ($) | Average loss, worst 5% of days ($) | Largest fall from a peak ($) |
| --- | --- | --- | --- | --- | --- |
| Unhedged |  |  | 57,695 | 133,207 | 2,572,837 |
| Simple (ES only) | 75.0% | 72% to 77% | 28,821 | 65,291 | 1,880,033 |
| Factor-neutral | 87.2% | 85% to 89% | 20,674 | 44,704 | 1,657,107 |
| Minimum-variance | 87.6% | 86% to 90% | 20,311 | 43,291 | 1,239,032 |
| Factor-neutral + CDX proxy | 90.7% | 89% to 92% | 17,553 | 37,780 | 1,246,737 |
| Minimum-variance + CDX proxy | 92.7% | 92% to 94% | 15,629 | 32,985 | 815,440 |

The 95% range comes from resampling month-long blocks of days. For minimum-variance minus factor-neutral, the range is -0.3 to +1.4 percentage points.

![Effectiveness](figures/backtest_effectiveness.png)

## Variance removed by calendar year

| Year | Simple (ES only) | Factor-neutral | Minimum-variance |
| --- | --- | --- | --- |
| 2012 | 74% | 76% | 81% |
| 2013 | 65% | 87% | 86% |
| 2014 | 72% | 87% | 88% |
| 2015 | 71% | 83% | 87% |
| 2016 | 76% | 85% | 84% |
| 2017 | 52% | 81% | 80% |
| 2018 | 84% | 79% | 83% |
| 2019 | 77% | 90% | 89% |
| 2020 | 79% | 84% | 83% |
| 2021 | 73% | 81% | 83% |
| 2022 | 79% | 94% | 94% |
| 2023 | 61% | 90% | 90% |
| 2024 | 59% | 88% | 89% |
| 2025 | 82% | 93% | 93% |
| 2026 | 76% | 91% | 91% |

## What the hedges cost

| Hedge | Average result per year ($) | Trading costs per year ($) | Traded per year ($M) |
| --- | --- | --- | --- |
| Unhedged | 697,003 |  |  |
| Simple (ES only) | 86,592 | 1,898 | 38.0 |
| Factor-neutral | 30,404 | 4,360 | 87.2 |
| Minimum-variance | 85,447 | 4,088 | 81.8 |
| Factor-neutral + CDX proxy | 74,986 | 4,773 | 81.2 |
| Minimum-variance + CDX proxy | 121,413 | 4,166 | 77.0 |

The average result is measured less reliably than the risk: it depends on how markets rose or fell in this period, and Yahoo's futures series are not built for measuring long-run returns.

## Robustness

Variance removed under other choices.

| Hedge | As reported | Without replaced futures days | Trading one day late | Without March 2020 |
| --- | --- | --- | --- | --- |
| Simple (ES only) | 75.0% | 75.8% | 75.0% | 74.9% |
| Factor-neutral | 87.2% | 87.7% | 87.1% | 87.7% |
| Minimum-variance | 87.6% | 88.2% | 87.5% | 88.7% |
| Factor-neutral + CDX proxy | 90.7% | 91.3% | 90.7% | 91.5% |
| Minimum-variance + CDX proxy | 92.7% | 93.3% | 92.6% | 93.2% |

The CDX proxy is built from HYG, which the book also holds, so the "+ CDX proxy" versions look better than a real CDX hedge would.
