# Cross-asset factor model and hedging: full report

Joram Ntiyakunze · January 2027 · Data through 28 December 2026

## 1. Summary

A portfolio of stocks, Treasuries and corporate bonds looks diversified, but a few
shared forces drive most of its daily swings. This project identifies those forces,
measures how exposed a sample $10M book is to them, and tests how much of the risk a few
liquid futures can remove. It uses only free public data.

**Main result.** Selling S&P 500, 10-year and 30-year Treasury futures, resized monthly
on past data only, removed **87.6% of the book's daily variance out of sample** (95%
range: 86% to 90%), from February 2012 to December 2026 and after assumed trading costs.

The project set out to answer four questions:

| Question | Answer |
| --- | --- |
| How many factors explain most of the cross-asset variance, and what are they? | Three explain 80.5%: risk-on/off (54.0%), interest rates (21.1%) and sector rotation (5.4%). Only the first two are stable over time. |
| How exposed is the sample book? | Almost entirely to the first two: 77.9% of its variance comes from risk-on/off and 19.2% from interest rates. |
| Can a few liquid instruments remove that risk, out of sample? | Yes. S&P 500 futures alone remove 75.0%. Adding two Treasury futures raises this to about 87%. |
| Do the hedges hold up in stress? | Mostly. They worked best in the 2022 rate shock, helped less in March 2020, and lost money in March 2023. |

Two findings qualify the headline:

- **Protection was expensive.** The hedge cut the average loss on the worst 5% of days by
  68%, but the book's average gain fell from $697,000 to $85,000 a year, because the hedge
  was short equities while they rose strongly.
- **Credit risk remains.** These futures cannot hedge a widening of corporate bond
  spreads. That gap matters most in a crisis such as March 2020.

## 2. Data

### 2.1 Sources

| Source | Series | Use |
| --- | --- | --- |
| Yahoo Finance | 17 ETFs, 4 futures, VIX | Returns, hedging, stress flag |
| FRED | Treasury yields (2, 5, 10 and 30 years), ICE BofA credit spreads | Labelling factors, checking the credit proxy |
| Ken French Data Library | Five factors plus momentum, daily | Independent check on the first factor |

The data starts on 4 January 2010 and covers 4,272 NYSE trading days. Every series was
aligned to the NYSE calendar. Yields were missing on 32 of those days and were carried
forward by one day. The 15 main ETFs had no missing days, no duplicates and no zero or
negative prices. The full checks are in the [data-quality report](data_quality.md).

### 2.2 A hidden problem: futures rolls

Futures contracts expire every quarter. Yahoo joins successive contracts into one
continuous series without adjusting for the price gap between them, so the switch from
one contract to the next can look like a market move. On 23 March 2015, the 30-year
Treasury future (ZB) appears to gain 10.4%. The matching ETF (TLT) moved -0.1%.

Comparing each future with its matching ETF shows where the errors are. They sit almost
entirely on two days per quarter: the expiry day and the trading day after it.

A second effect shows up in the S&P 500 future (ES). It trades in steps of 0.25 points,
yet on 36 of 67 quarterly expiry Fridays Yahoo's closing value is not a multiple of 0.25.
On all other days this happens once in 4,206. These values are probably the contract's
final settlement price, which is set from that morning's opening prices and is not a
closing price.

This matters most at the worst possible time. 20 March 2020 was an expiry day. Yahoo
shows ES up 1.5% that day while SPY fell 4.3%, and then down 8.9% on the next trading
day while SPY fell 2.6%.

**Why not simply drop those days?** Because the ETF moves on them are real, and some are
among the most important in the sample. Only the futures return was replaced, and only
when it failed a test:

1. Look only at the expiry day and the trading day after it.
2. Estimate the future's normal beta to its ETF from the previous 252 trading days,
   leaving out roll days.
3. If the gap between the future and beta × ETF is more than five times its usual size
   (a robust standard deviation), use beta × ETF as the futures return instead.

| Future | Matching ETF | Returns replaced | Share of days | Correlation before | After |
| --- | --- | --- | --- | --- | --- |
| ES (S&P 500) | SPY | 68 | 1.6% | 0.975 | 0.991 |
| NQ (Nasdaq 100) | QQQ | 70 | 1.6% | 0.976 | 0.989 |
| ZN (10-year Treasury) | IEF | 42 | 1.0% | 0.925 | 0.951 |
| ZB (30-year Treasury) | TLT | 28 | 0.7% | 0.886 | 0.925 |

Part of the higher correlation is automatic, because the replacement values come from the
ETF. This slightly favours the hedges, so Section 6.4 repeats the main test without the
replaced days. The result does not depend on them.

### 2.3 A stand-in for CDX

Banks usually hedge credit with CDX, an index of credit default swaps. No free source
publishes daily CDX data, so this project uses a **CDX proxy**: long high-yield bonds
(HYG), short Treasuries (IEF) to take out the interest-rate part.

The size of the Treasury position needs care. The obvious method, regressing HYG on IEF,
fails: over two-year windows the beta is negative in most years, averaging -0.57 in 2020.
Following it would mean *buying* Treasuries, which adds rate risk. The reason is that HYG
also moves with equities, which usually moved against Treasuries over much of this period,
and that hides its own sensitivity to rates.

Two alternatives were compared with HYHG, a real ETF that holds high-yield bonds with the
interest-rate risk hedged:

| Version | Weekly correlation with HYHG | Return, Jan–Sep 2022 | Return, March 2020 |
| --- | --- | --- | --- |
| HYG alone | 0.86 | -15.3% | -10.0% |
| HYG minus beta × IEF, holding SPY constant | 0.91 | -11.7% | -10.8% |
| **HYG minus 0.5 × IEF (used)** | **0.93** | **-7.8%** | **-11.9%** |
| HYHG itself | 1.00 | -4.8% | -11.7% |

The fixed version tracks HYHG best and is the simplest. The 0.5 is an assumption: HYG has
roughly half the interest-rate sensitivity of IEF.

## 3. What drives these markets

### 3.1 Method

Principal component analysis (PCA) finds the combinations of series that explain as much
of the shared movement as possible. Each series is first standardized, so that volatile
ones do not dominate:

$$Z_{t,i} = \frac{r_{t,i} - \mu_i}{\sigma_i}, \qquad \frac{1}{T-1} Z^\top Z = V \Lambda V^\top$$

The columns of $V$ are the loadings, which show how strongly each series moves with each
driver. The eigenvalues in $\Lambda$ give the share of variance explained.

PCA uses 15 series: nine equity ETFs, three Treasury ETFs, investment-grade credit (LQD),
high yield (HYG) and the daily change in VIX. Futures, yields and JNK were left out on
purpose. They nearly duplicate series already in the set, and counting the same risk
twice would inflate the variance explained.

### 3.2 Three drivers

![Variance explained](figures/variance_explained.png)

Three components pass the 80% target set in advance, though only just (80.5%).

![Loadings](figures/loadings.png)

- **PC1, risk-on/off (54.0%).** All equities and high yield rise together while VIX falls.
  The Fama-French market factor, built from different data, explains 95% of it on its own.
- **PC2, interest rates (21.1%).** Treasuries and investment-grade bonds move together.
  Its correlation with the change in the 10-year yield is -0.90.
- **PC3, sector rotation (5.4%).** Utilities and energy against technology. Its
  correlation with utilities minus Nasdaq 100 returns is 0.79.

**There is no separate credit driver in this set.** High yield moves mainly with PC1 and
investment-grade bonds with PC2. That does not mean credit risk is absent. With only two
credit series out of 15, PCA has little reason to give it a component of its own, and
Section 7 shows that it matters in a crisis.

### 3.3 Are the drivers stable?

PCA was repeated every month on the previous two years, giving 180 windows. Similarity
compares each window's loadings with those of the full history: 1 means identical, 0 means
unrelated.

| Driver | Median similarity | Lowest |
| --- | --- | --- |
| PC1 Risk-on/off | 0.97 | 0.88 |
| PC2 Interest rates | 0.96 | 0.87 |
| PC3 Sector rotation | 0.77 | 0.02 |

![Stability](figures/stability.png)

PC1 and PC2 are dependable. PC3 is not: what the third component represents changes from
window to window, so the label "sector rotation" describes the average, not every period.
Three components are not always enough either. In 42 windows it took four to reach 80%,
and in 30 windows two were enough.

The bottom panel shows the most important change. Until spring 2022, Treasuries loaded
negatively on PC1: they tended to gain when risky assets fell. In the two-year window
ending June 2022 the sign turned positive, and it has stayed positive since. **Treasuries
stopped offsetting equity risk.** A hedge built on the old relationship would have been
wrong in exactly the year it was needed.

## 4. Where the book's risk comes from

### 4.1 The sample book

| Part | ETF | Amount |
| --- | --- | --- |
| US large-cap equity | SPY | $2M |
| US small-cap equity | IWM | $1M |
| Developed markets outside the US | EFA | $1M |
| Investment-grade credit | LQD | $3M |
| High-yield credit | HYG | $2M |
| Long Treasuries | TLT | $1M |

Small-cap and overseas equities are included on purpose. If the equity part were only
SPY, an S&P 500 future would hedge it almost perfectly, and the test would be too easy.

### 4.2 Exposure to the drivers

Each instrument's return was regressed on the three drivers, scaled to a standard
deviation of 1:

$$r_{i,t} = \alpha_i + \sum_{j=1}^{3} \beta_{ij} F_{j,t} + \varepsilon_{i,t}$$

Standard errors are Newey-West, because daily returns are autocorrelated and their
volatility changes over time. The drivers explain between 65% (XLU) and 96% (SPY) of each
instrument's variance. The [exposures report](exposures.md) lists every instrument.

![Beta heatmap](figures/beta_heatmap.png)

Adding up the holdings gives the book's exposure, in dollars gained or lost when a driver
rises by one standard deviation:

| Holding | PC1 Risk-on/off | PC2 Interest rates | PC3 Sector rotation |
| --- | --- | --- | --- |
| SPY | +21,062 | +922 | -1,801 |
| IWM | +12,641 | +638 | +225 |
| EFA | +10,449 | +686 | +369 |
| LQD | +2,528 | +12,600 | +308 |
| HYG | +8,224 | +2,853 | +1,442 |
| TLT | -3,182 | +7,969 | -787 |
| **Book** | **+51,722** | **+25,668** | **-244** |

Equities are 40% of the money but 85% of the risk-on/off exposure. LQD and TLT supply 80%
of the interest-rate exposure. In total, the drivers explain 97.1% of the book's variance:
77.9% from PC1 and 19.2% from PC2. PC3 contributes almost nothing, because the book does
not favour particular sectors.

### 4.3 A trap in reading PCA over time

Repeating the risk split on the latest two years suggests that interest-rate risk has
nearly vanished:

| Share of the book's risk | Full history | Latest two years |
| --- | --- | --- |
| PC1 Risk-on/off | 77.9% | 94.8% |
| PC2 Interest rates | 19.2% | 3.3% |
| Unexplained | 2.9% | 1.9% |

It has not. Regressing the book directly on SPY and IEF, which mean the same thing in both
periods, gives a different picture. A typical move in Treasuries is worth $21,860 in the
latest two years, against $21,737 over the full history.

What changed is the content of the components. Treasuries now move slightly with PC1, so
part of the rate risk is counted there. Two practical lessons follow: a hedge must cover
PC1 and PC2 together, and PCA results should be checked against plain market variables.

## 5. Three hedges

A hedge is a vector $h$ of positions, each a fraction of the book's value. With $r_B$ the
book's return and $r_H$ the returns of the hedge instruments, the hedged return is
$r_B + h^\top r_H$.

1. **Simple.** Sell ES futures only, sized to minimize the variance of the hedged book.
   This is the baseline.
2. **Factor-neutral.** Bring the book's exposure to all three drivers close to zero:

   $$\min_h \; \lVert \beta_B + B^\top h \rVert^2 + \lambda \lVert h \rVert^2$$

   Here $\beta_B$ holds the book's betas and $B$ those of the hedge instruments.
3. **Minimum-variance.** Ignore the drivers and minimize the variance directly:

   $$h = -\Sigma_{HH}^{-1} \, \Sigma_{HB}$$

Hedges 2 and 3 use ES, ZN and ZB futures. Effectiveness is the share of variance removed:

$$1 - \frac{\mathrm{Var}(\text{hedged})}{\mathrm{Var}(\text{unhedged})}$$

### 5.1 Why the factor-neutral hedge needs a penalty

ZN and ZB behave so similarly that, without the penalty $\lambda$, the solution plays one
against the other in huge size to cancel the small PC3 exposure. On the latest two years:

| $\lambda$ | ES | ZN | ZB | Variance removed |
| --- | --- | --- | --- | --- |
| 0 | -0.40 | **+3.26** | **-2.22** | 34.6% |
| 0.001 | -0.49 | +0.14 | -0.51 | 91.5% |
| 0.01 (used) | -0.50 | -0.14 | -0.36 | 92.4% |
| 0.05 | -0.48 | -0.14 | -0.31 | 92.8% |
| 0.1 | -0.46 | -0.13 | -0.27 | 92.5% |

*Positions as a fraction of the book.* With no penalty, the hedge would buy $33M of ZN
against a $10M book, be neutral to all three drivers on paper, and remove only a third of
the variance. Any value between 0.01 and 0.1 gives nearly the same result, so the exact
choice matters little.

### 5.2 The hedges today

Sized on the two years to 28 December 2026, in contracts for the $10M book:

| Hedge | ES | ZN | ZB |
| --- | --- | --- | --- |
| Simple | -13 | – | – |
| Factor-neutral | -13 | -13 | -34 |
| Minimum-variance | -13 | -18 | -26 |

![Hedge volatility](figures/hedge_volatility.png)

The simple hedge removes the equity risk but leaves the book's rate risk where it was: a
typical Treasury move is still worth about $22,000. These figures are in-sample. The next
section contains the fair test.

## 6. Does it work out of sample?

### 6.1 Design

At each month end, every hedge is sized on the previous two years (504 trading days) and
held for the next month. This is repeated 179 times. Scaling, PCA, betas and hedge sizes
are all estimated again inside each window, so no future information is used.

Trading costs are assumed to be 0.5 basis points for futures and 2 for ETFs. They cover
each monthly resize and a quarterly roll of the futures.

To test for look-ahead, all data after 30 June 2014 was replaced with random numbers. Every
hedge chosen up to that date stayed exactly the same.

### 6.2 Results

| Hedge | Variance removed | 95% range | Daily volatility | Average loss, worst 5% of days | Largest fall from a peak |
| --- | --- | --- | --- | --- | --- |
| None | – | – | $57,695 | $133,207 | $2,572,837 |
| Simple (ES only) | 75.0% | 72% to 77% | $28,821 | $65,291 | $1,880,033 |
| Factor-neutral | 87.2% | 85% to 89% | $20,674 | $44,704 | $1,657,107 |
| **Minimum-variance** | **87.6%** | **86% to 90%** | **$20,311** | **$43,291** | **$1,239,032** |

*The ranges come from resampling month-long blocks of days 2,000 times.*

![Effectiveness over time](figures/backtest_effectiveness.png)

- **Treasury futures are worth adding.** They raise the variance removed from 75% to about
  87%. The improvement was largest in years when rates drove markets, such as 2023 (from
  61% to 90%) and 2024 (from 59% to 89%).
- **The two better hedges are tied.** The gap between them has a 95% range of -0.3 to +1.4
  percentage points. The factor model explains *why* the hedge works, but it does not beat
  simply minimizing variance.
- **The result varies.** By calendar year, the minimum-variance hedge removed between 80%
  (2017) and 94% (2022).

### 6.3 How much is lost by not knowing the future?

Very little. The fair comparison uses the same days for both versions:

| Minimum-variance hedge | Sized with hindsight | Walk-forward |
| --- | --- | --- |
| Latest two years | 92.8% | 92.5% |
| Full test, 2012–2026 | 88.6% | 87.6% |

*For the full test, "with hindsight" means the best single hedge held for all 15 years.*

The small gap makes sense: the minimum-variance hedge estimates only three numbers from
504 days. The latest two years look better than the full period because markets were easier
to hedge, not because of overfitting.

### 6.4 Robustness

| Minimum-variance hedge | Variance removed |
| --- | --- |
| As reported | 87.6% |
| Without the corrected futures days | 88.2% |
| Trading one day late | 87.5% |
| Without March 2020 | 88.7% |

### 6.5 What the protection cost

| Hedge | Average gain per year | Trading costs per year |
| --- | --- | --- |
| None | $697,003 | – |
| Simple (ES only) | $86,592 | $1,898 |
| Factor-neutral | $30,404 | $4,360 |
| Minimum-variance | $85,447 | $4,088 |

The minimum-variance hedge cost about $612,000 a year. Nearly all of it came from being
short S&P 500 futures, which lost $668,000 a year as equities rose. The short Treasury
positions earned about $60,000 a year, and trading costs were small.

This is the expected price of removing market risk: a book hedged this completely gives up
most of the reward for holding it. In practice, a manager would more likely hedge part of
the exposure, or hedge only for a limited time. These averages are also less certain than
the risk figures. They depend on a period of strong equity returns, and Yahoo's futures
series is not built for measuring long-run returns.

### 6.6 Adding the CDX proxy

Adding the CDX proxy as a fourth instrument raises the variance removed to 92.7% for the
minimum-variance hedge and 90.7% for the factor-neutral one. This is not the headline,
because the proxy is built from HYG and the book owns $2M of HYG. Selling the proxy partly
just cancels an existing position, which a real CDX contract would not do so neatly.

## 7. Stress tests

### 7.1 Bad days

| | Unhedged | Minimum-variance | Reduction |
| --- | --- | --- | --- |
| 95% Value at Risk | $83,887 | $25,874 | 69% |
| 95% Expected Shortfall | $133,207 | $43,291 | 68% |
| 99% Value at Risk | $142,819 | $43,695 | 69% |
| 99% Expected Shortfall | $233,398 | $83,012 | 64% |

Value at Risk is the loss exceeded on only 5% or 1% of days. Expected Shortfall is the
average loss on those days. Protection is slightly weaker for the most extreme losses, and
the 99% figures rest on only about 37 days.

### 7.2 Three crises

Each hedge was sized only on data available at the time.

![Stress periods](figures/stress_periods.png)

**Rate shock, January to September 2022: the hedge worked.** Stocks and bonds fell
together, and the book lost $2.42M. The minimum-variance hedge cut that to $126,000,
because it was short both. Selling only S&P 500 futures still left a loss of $1.14M.

**Covid crash, March 2020: it helped, but not enough.** The book lost $804,000 and the
hedged book $571,000. Short equity futures gained $416,000, but that did not cover two
other losses:

- LQD and HYG lost $357,000 as credit spreads widened sharply.
- The short Treasury positions lost $183,000, because Treasuries rallied over the month.

With the CDX proxy included, the loss was $322,000. That figure is flattering for the
reason given in Section 6.6, but it points to what was missing: a hedge for credit.

**Regional banks, March 2023: it backfired.** The unhedged book gained $266,000, and the
hedged book lost $72,000. On 13 March, the first trading day after Silicon Valley Bank
failed, investors rushed into Treasuries. The short Treasury futures lost $77,000 that
day. Normally, gains on the book's own bonds would offset most of that, but LQD and TLT
together gained only about $5,000, and HYG lost $11,000.

### 7.3 Do hedge ratios change under stress?

A common worry is that correlations shift in a crisis and make the hedge wrong. To test
this, days were split by whether VIX had closed above 25 on the day before. Using the
previous day avoids a bias, since VIX jumps *because* stocks fall.

| Best position, after the fact | Calm days | Stressed days | t-statistic of the difference |
| --- | --- | --- | --- |
| ES | -$5.07M | -$5.42M | 2.0 |
| ZN | -$2.73M | -$3.02M | 0.2 |
| ZB | -$1.84M | -$1.68M | -0.2 |

The best hedge barely changes. Using the calm-day hedge on stressed days removes 89.1% of
the variance, against 89.5% for the best fixed hedge for those days. The shift that
mattered was slow: the change in the stock-bond relationship in 2022, which monthly
resizing picked up.

## 8. Limitations

- **Futures data.** Yahoo's continuous series needed corrections (Section 2.2). A
  professional source would provide properly adjusted contracts.
- **No true credit hedge.** The CDX proxy has ETF tracking error and bond liquidity effects
  that real CDX does not, and it overlaps with the book.
- **Cost assumptions.** Trading costs are assumed, not measured. They leave out market
  impact, margin funding and the wider spreads typical of a crisis.
- **Simplified trading.** Positions are fractional and kept at constant size within each
  month, and trades happen at the closing price.
- **One book, one period.** The results describe this portfolio in a period of mostly
  rising equities. A book with concentrated sector or single-stock positions would have
  more risk that these futures cannot hedge.
- **Few crises.** Three stress periods are examples, not a statistical sample.
- **Timing.** ETFs, futures and yields are not all priced at the same moment of the day,
  which adds noise and probably lowers the measured effectiveness slightly.

## 9. Possible next steps

1. Replace the proxy with real CDX data and repeat the March 2020 test.
2. Hedge only part of the exposure, and show the trade-off between risk removed and return
   given up.
3. Add options to cap extreme losses without giving up most of the gains. This was left out
   because free option prices are not available.
4. Repeat the analysis on weekly returns, to reduce the timing noise.
5. Use estimates that weight recent days more, and test whether they adapt faster to
   changes such as the one in 2022.

## Appendix: reproducing the results

The [README](../README.md) explains how to run the project. Each step has its own report:
[data quality](data_quality.md), [factors](factors.md), [exposures](exposures.md),
[hedging](hedging.md), [backtest](backtest.md) and [tail risk](tail_risk.md). All settings
are in [config.yaml](../config.yaml).

A few figures come from one-off checks on the same saved data and are not printed by the
scripts:

- Section 2.2: the count of invalid closing prices, and correlations before and after the
  correction
- Section 2.3: the comparison of CDX proxies
- Section 5.1: the penalty table
- Section 6.1: the look-ahead test
- Section 6.3: the comparison with hindsight
- Sections 6.5 and 7.2: gains and losses by position

The data was downloaded on 29 December 2026. Yahoo revises its adjusted prices over time,
so a later download will give slightly different numbers.
