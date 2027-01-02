# Hedging a multi-asset portfolio with three futures

Joram Ntiyakunze · January 2027 · [Code and full report](https://github.com/jokunze/cross_asset_factor_hedging)

**Question.** A $10M book of stocks (40%), corporate bonds (50%) and long Treasuries (10%)
looks diversified. What really drives its risk, and how much of it can a few liquid futures
remove?

**Answer.** Two forces, equity risk and interest rates, cause 97% of its daily variance.
Selling S&P 500, 10-year and 30-year Treasury futures removed **87.6% of the variance out of
sample**, from 2012 to 2026 and after assumed trading costs (95% range: 86% to 90%).

![Variance removed out of sample](figures/backtest_effectiveness.png)

| | Unhedged | Minimum-variance hedge |
| --- | --- | --- |
| Typical daily swing | $57,700 | $20,300 |
| Average loss, worst 5% of days | $133,200 | $43,300 |
| Largest fall from a peak | $2.57M | $1.24M |
| Average gain per year | $697,000 | $85,400 |

**How it was done**

- Principal component analysis on 15 ETF and volatility series found the shared drivers. Three
  explain 80.5% of the variance.
- Three hedges were compared: S&P 500 futures only, factor-neutral and minimum-variance.
- Each hedge was resized monthly, using only the previous two years of data.

**What I found**

1. **Hedging equities alone is not enough.** It removes 75% of the variance and leaves the
   interest-rate risk untouched.
2. **Treasuries stopped offsetting equity risk in 2022.** Resizing the hedge monthly picked up
   the change. From January to September 2022, it cut a $2.42M loss to $0.13M.
3. **Free futures data hides errors.** Yahoo's prices jump when contracts expire, including
   during the March 2020 crash. I found these errors by comparing futures with matching ETFs,
   and corrected them.

**Where it falls short**

- Protection is expensive: the hedge gave up most of the gains while stocks rose strongly.
- It cannot hedge credit risk. In March 2020 it only cut an $804,000 loss to $571,000.
- In March 2023 it turned a $266,000 gain into a $72,000 loss, when Treasuries rallied.

**Tools and data.** Python (pandas, scikit-learn, statsmodels), with free data from Yahoo
Finance, FRED and the Ken French library.
