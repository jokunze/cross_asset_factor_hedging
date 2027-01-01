# Tail risk and stress tests

Walk-forward results from 2012-02-01 to 2026-12-28, after trading costs. Written by `src/tail_risk.py`; run it again instead of editing this file.

## Bad days

VaR is the daily loss exceeded on only 5% or 1% of days. Expected Shortfall (ES) is the average loss on those days. Both use the actual history, with no model. The 99% figures rest on about 37 days.

| Hedge | 95% VaR ($) | 95% ES ($) | 95% ES cut | 99% VaR ($) | 99% ES ($) | 99% ES cut |
| --- | --- | --- | --- | --- | --- | --- |
| Unhedged | 83,887 | 133,207 |  | 142,819 | 233,398 |  |
| Simple (ES only) | 42,875 | 65,291 | 51% | 74,121 | 109,793 | 53% |
| Factor-neutral | 27,445 | 44,704 | 66% | 49,366 | 85,572 | 63% |
| Minimum-variance | 25,874 | 43,291 | 68% | 43,695 | 83,012 | 64% |
| Factor-neutral + CDX proxy | 23,349 | 37,780 | 72% | 40,483 | 73,423 | 69% |
| Minimum-variance + CDX proxy | 21,585 | 32,985 | 75% | 34,183 | 59,530 | 74% |

## Stress periods

"Largest fall" is from a peak within the period.

![Stress periods](figures/stress_periods.png)

### Covid crash, Mar 2020

22 trading days.

| Hedge | Total ($) | Worst day ($) | Largest fall ($) | Variance removed |
| --- | --- | --- | --- | --- |
| Unhedged | -803,762 | -628,627 | 2,266,575 |  |
| Simple (ES only) | -435,678 | -403,518 | 1,342,580 | 76% |
| Factor-neutral | -586,297 | -283,475 | 1,138,937 | 85% |
| Minimum-variance | -571,064 | -309,645 | 1,192,027 | 83% |
| Factor-neutral + CDX proxy | -509,579 | -246,185 | 1,012,876 | 87% |
| Minimum-variance + CDX proxy | -322,039 | -188,933 | 767,918 | 90% |

### Rate shock, Jan-Sep 2022

188 trading days.

| Hedge | Total ($) | Worst day ($) | Largest fall ($) | Variance removed |
| --- | --- | --- | --- | --- |
| Unhedged | -2,424,288 | -323,498 | 2,455,184 |  |
| Simple (ES only) | -1,136,910 | -140,649 | 1,246,508 | 78% |
| Factor-neutral | 86,516 | -81,236 | 272,993 | 92% |
| Minimum-variance | -125,597 | -69,108 | 343,210 | 92% |
| Factor-neutral + CDX proxy | 64,982 | -57,887 | 276,870 | 94% |
| Minimum-variance + CDX proxy | -29,003 | -51,202 | 222,224 | 95% |

### Regional banks, Mar 2023

23 trading days.

| Hedge | Total ($) | Worst day ($) | Largest fall ($) | Variance removed |
| --- | --- | --- | --- | --- |
| Unhedged | 265,513 | -83,507 | 217,464 |  |
| Simple (ES only) | 83,679 | -48,092 | 76,604 | 69% |
| Factor-neutral | -90,882 | -106,691 | 268,512 | 64% |
| Minimum-variance | -71,634 | -101,152 | 249,093 | 68% |
| Factor-neutral + CDX proxy | -71,878 | -88,349 | 224,538 | 77% |
| Minimum-variance + CDX proxy | -35,408 | -62,796 | 157,248 | 88% |

## Calm against stressed markets

A day is stressed when VIX closed above 25 the day before. Variance removed by the walk-forward hedges on each type of day:

| Hedge | Calm (3,344 days) | Stressed (404 days) |
| --- | --- | --- |
| Simple (ES only) | 69.8% | 81.1% |
| Factor-neutral | 86.8% | 87.6% |
| Minimum-variance | 87.8% | 87.4% |
| Factor-neutral + CDX proxy | 90.7% | 90.8% |
| Minimum-variance + CDX proxy | 92.0% | 93.4% |

The futures positions that would have minimized the variance on each type of day, from 2010-01-05. These are measured after the fact.

| Future | Calm days ($) | Stressed days ($) | t-stat of the difference |
| --- | --- | --- | --- |
| ES=F | -5,071,536 | -5,419,033 | +2.0 |
| ZN=F | -2,725,251 | -3,016,232 | +0.2 |
| ZB=F | -1,841,868 | -1,683,665 | -0.2 |

On stressed days, the calm-day hedge removes 89.1% of the variance; the best possible fixed hedge for those days removes 89.5%.
