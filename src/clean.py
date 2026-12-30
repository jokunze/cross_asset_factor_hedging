"""Clean the raw data and save it in data/processed/. Raw files are only read.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\clean.py

Files written:
    prices.parquet     adjusted closes on NYSE days; futures corrected for rolls
    rates.parquet      yields and credit spreads on NYSE days, in percent
    roll_fixes.csv     every futures return that was replaced, old and new

The corrected futures are an index that starts at the first raw price. Use them
for returns: their level drifts away from the quoted price after the first fix.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

FUTURES = {  # future: (matching ETF, contract type)
    "ES=F": ("SPY", "equity"),
    "NQ=F": ("QQQ", "equity"),
    "ZN=F": ("IEF", "treasury"),
    "ZB=F": ("TLT", "treasury"),
}
GAP_LIMIT = 5  # replace gaps larger than this many robust standard deviations
WINDOW = 252  # past trading days used for beta and the normal gap size
MIN_DAYS = 20  # needed twice (beta, then gap size) before the first roll, about day 50


def roll_days(nyse, kind):
    """Expiry day and the next trading day, for each Mar/Jun/Sep/Dec contract."""
    positions = []
    for (year, month), days in nyse.to_series().groupby([nyse.year, nyse.month]):
        if month % 3:
            continue
        if kind == "equity":  # third Friday, or the trading day before a holiday
            first = pd.Timestamp(year, month, 1)
            third_friday = first + pd.Timedelta(days=(4 - first.day_of_week) % 7 + 14)
            if nyse[-1] < third_friday:
                continue  # the data ends before this expiry
            expiry = days[days <= third_friday].iloc[-1]
        else:  # seventh trading day before the last one of the month
            # The final month may be incomplete, so count on a weekday calendar
            month_end = pd.Timestamp(year, month, 1) + pd.offsets.BMonthEnd(1)
            future_days = pd.bdate_range(nyse[-1], month_end)[1:]
            full = days.index.append(future_days)
            if full[-8] > nyse[-1]:
                continue
            expiry = full[-8]
        position = nyse.get_loc(expiry)
        positions += [position, position + 1]
    return nyse[[p for p in positions if p < len(nyse)]]


def fix_rolls(future, etf, rolls):
    """Replace futures returns distorted by a roll with beta x ETF return.

    Beta and the normal gap size use only earlier days, so nothing looks ahead.
    """
    returns = pd.DataFrame(
        {
            "future": future.pct_change(fill_method=None),
            "etf": etf.pct_change(fill_method=None),
        }
    )
    is_roll = returns.index.isin(rolls)
    # Blank out roll days so they do not distort the estimates
    normal = returns[~is_roll].reindex(returns.index)

    def past(series, statistic):
        window = series.rolling(WINDOW, min_periods=MIN_DAYS)
        return getattr(window, statistic)().shift(1)

    beta = past(normal["future"] * normal["etf"], "mean") / past(
        normal["etf"] ** 2, "mean"
    )
    expected = beta * returns["etf"]
    gap = returns["future"] - expected
    spread = 1.4826 * past(gap.mask(is_roll).abs(), "median")
    replace = is_roll & (gap.abs() > GAP_LIMIT * spread)

    fixed = returns["future"].mask(replace, expected)
    index = (1 + fixed.fillna(0)).cumprod() * future.iloc[0]
    log = pd.DataFrame(
        {
            "etf_return": returns["etf"],
            "beta": beta,
            "old_return": returns["future"],
            "new_return": expected,
        }
    )[replace]
    return index, log


def main():
    yahoo = pd.read_parquet(RAW / "yahoo.parquet")
    fred = pd.read_parquet(RAW / "fred.parquet")

    prices = yahoo.pivot(index="date", columns="ticker", values="adj_close")
    prices = prices[yahoo["ticker"].unique()]
    nyse = prices["SPY"].dropna().index  # SPY trades on every NYSE day

    # Keep NYSE days only and carry a value forward by at most one day
    prices = prices.reindex(nyse).ffill(limit=1)
    rates = fred.pivot(index="date", columns="series", values="value")
    rates = rates[fred["series"].unique()].reindex(nyse).ffill(limit=1)

    logs = []
    for future, (etf, kind) in FUTURES.items():
        rolls = roll_days(nyse, kind)
        prices[future], log = fix_rolls(prices[future], prices[etf], rolls)
        log.insert(0, "future", future)
        logs.append(log)
        print(f"{future}: replaced {len(log)} of {len(rolls)} roll-day returns")

    # Only series that start late may have gaps, and only before their first value
    for name, series in [*prices.items(), *rates.items()]:
        gaps = int(series.loc[series.first_valid_index() :].isna().sum())
        if gaps:
            print(f"warning: {name} still has {gaps} missing days")

    OUT.mkdir(parents=True, exist_ok=True)
    prices.to_parquet(OUT / "prices.parquet")
    rates.to_parquet(OUT / "rates.parquet")
    pd.concat(logs).to_csv(OUT / "roll_fixes.csv", float_format="%.6f")
    print(f"saved {len(nyse)} days to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
