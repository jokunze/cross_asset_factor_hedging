# Cross-asset factor model and hedging

What drives a portfolio of stocks, Treasuries and corporate bonds, and how much of
that risk can a few liquid futures remove? This project finds the shared risk
drivers with PCA, measures a sample $10M book's exposure to them, and tests three
hedges in a walk-forward backtest. It uses only free public data.

**Main result: a monthly resized hedge in three futures (S&P 500, 10-year and 30-year
Treasury) removed 87.6% of the book's daily variance out of sample**, after assumed
trading costs, from February 2012 to December 2026 (95% range: 86% to 90%).

![Variance removed out of sample](reports/figures/backtest_effectiveness.png)

## Results

The book holds 40% equities (SPY, IWM, EFA), 30% investment-grade credit (LQD), 20%
high yield (HYG) and 10% long Treasuries (TLT).

| Hedge | Variance removed | Average loss, worst 5% of days | Largest fall from a peak | Average gain per year |
| --- | --- | --- | --- | --- |
| None | – | $133,200 | $2.57M | $697,000 |
| S&P 500 futures only | 75.0% | $65,300 | $1.88M | $86,600 |
| Factor-neutral | 87.2% | $44,700 | $1.66M | $30,400 |
| **Minimum-variance** | **87.6%** | **$43,300** | **$1.24M** | **$85,400** |

- **Three drivers explain 80.5% of the variance** across 15 series: risk-on/off (54%),
  interest rates (21%) and sector rotation (5%). The Fama-French market factor alone
  explains 95% of the first one.
- **Hedging equities alone is not enough.** It leaves the book's interest-rate risk
  untouched. Adding Treasury futures raises the variance removed from 75% to about 87%.
- **Treasuries stopped offsetting equity risk in 2022.** Their loading on the risk-on/off
  driver turned positive in the two-year window ending June 2022 and has stayed positive.
- **The two better hedges are statistically tied.** The gap between them has a 95% range
  of -0.3 to +1.4 percentage points.
- **Protection has a price.** The hedge also gave up most of the book's gains, in a
  period when stocks rose strongly.

### Stress periods

Total gain or loss, with each hedge sized only on data available at the time.

| Period | Unhedged | Minimum-variance hedge |
| --- | --- | --- |
| Covid crash, March 2020 | -$804K | -$571K |
| Rate shock, January-September 2022 | -$2,424K | -$126K |
| Regional banks, March 2023 | +$266K | -$72K |

The hedge worked best in 2022, when stocks and bonds fell together. It helped less in
March 2020, because these futures cannot hedge a credit sell-off. In March 2023 it lost
money: investors rushed into Treasuries while the hedge was short Treasury futures.

## Method

1. **Clean the data.** Align every series to NYSE trading days and correct the false
   jumps in Yahoo's futures data around contract expiry.
2. **Find the drivers.** Run PCA on standardized daily returns, over the full history and
   in rolling two-year windows, and check the result against the Ken French factors.
3. **Measure exposures.** Regress each instrument on the drivers, with Newey-West errors,
   and split the book's risk into explained and unexplained parts.
4. **Build three hedges:** S&P 500 futures only, factor-neutral (ridge-penalized least
   squares) and minimum-variance.
5. **Test them walk-forward.** At each month end, size every hedge on the past two years
   only, hold it for the next month, and subtract trading costs.
6. **Stress them.** Compute VaR and Expected Shortfall, replay three crises, and compare
   calm with high-VIX markets.

To check for look-ahead, all data after a cut-off date was replaced with random numbers:
every hedge up to that date stayed the same. The 87.6% result stays between 87.5% and
88.7% when the corrected futures days are left out, trades happen a day late, or March
2020 is dropped.

## Reports

**[Full report](reports/report.md)**: method, results and limitations in one document.
The shorter reports below are written by the scripts:

| Report | Question it answers |
| --- | --- |
| [Data quality](reports/data_quality.md) | Can the raw data be trusted, and where not? |
| [Factors](reports/factors.md) | What are the shared drivers, and are they stable? |
| [Exposures](reports/exposures.md) | Where does the book's risk come from? |
| [Hedging](reports/hedging.md) | What does each hedge look like today? (in-sample) |
| [Backtest](reports/backtest.md) | How well did the hedges work out of sample? |
| [Tail risk](reports/tail_risk.md) | What happened on bad days and in crises? |

## Run it yourself

Needs Python 3.13. No API keys.

```
git clone https://github.com/jokunze/cross_asset_factor_hedging.git
cd cross_asset_factor_hedging
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` (Windows PowerShell) or
`source .venv/bin/activate` (macOS, Linux). Then:

```
pip install -r requirements.txt

python src/download.py
python src/quality.py
python src/clean.py
python src/returns.py
python src/factors.py
python src/exposures.py
python src/hedging.py
python src/backtest.py
python src/tail_risk.py
```

Tickers, portfolio weights, window length and cost assumptions are in
[config.yaml](config.yaml). [requirements-lock.txt](requirements-lock.txt) lists the
exact package versions used (Windows). The data is not included in the repo. A new
download includes later dates and Yahoo's latest price revisions, so your numbers will
differ slightly.

## Limitations

- **Futures prices are approximate.** Yahoo's continuous futures series has errors around
  contract expiry. On up to 1.6% of days, the futures return was replaced with an estimate
  from the matching ETF, which slightly flatters the hedges. Without those days, the main
  result is 88.2%.
- **Average gains are less reliable than risk.** They depend on the period, and this
  futures data is not built for measuring long-run returns.
- **No real credit hedge.** Free daily CDX data does not exist. The reports also test a
  "CDX proxy" (long HYG, short half as much IEF), which raises the result to 92.7%. The
  book itself holds HYG, so that overstates what a real CDX hedge would do, and it is not
  the headline.
- **Costs are assumptions:** 0.5 bp for futures and 2 bp for ETFs, with no market impact.
- **Positions are fractional.** Real futures trade in whole contracts.

## Data sources

[Yahoo Finance](https://finance.yahoo.com) through
[yfinance](https://pypi.org/project/yfinance/) (ETFs, futures, VIX),
[FRED](https://fred.stlouisfed.org) (Treasury yields, ICE BofA credit spreads) and the
[Ken French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html).

This is a research project, not investment advice.
