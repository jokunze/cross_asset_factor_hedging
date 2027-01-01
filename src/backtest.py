"""Walk-forward backtest of the hedges. Writes reports/backtest.md.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\backtest.py

At each month end, every hedge is sized on the past two years only, then held for
the next month. Daily results are saved in data/processed/ for the stress tests:
    backtest_pnl.parquet         daily gain or loss after costs, % of the book
    backtest_positions.parquet   positions chosen at each month end

Assumptions: the book and the hedges are kept at constant dollar size within a
month, trades happen at the closing price, and the book's own costs are ignored.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from exposures import book_weights
from factors import (
    AQUA, AXIS, BLUE, DATA, DAYS_PER_YEAR, GRID, MUTED, ORANGE, REPORTS, ROOT, save, style,
)
from hedging import size_hedges
from quality import table

HEADLINE = ["Simple (ES only)", "Factor-neutral", "Minimum-variance"]


def walk_forward(returns, pca_data, weights, cfg, window):
    """Positions for each month end, sized on the `window` days up to that close."""
    days = returns.index
    month_ends = days.to_series().groupby(days.to_period("M")).last()
    rows = {}
    for day in month_ends[:-1]:  # the last one has no following month to hold
        past = returns.loc[:day].tail(window)
        if len(past) == window:
            hedges = size_hedges(past, pca_data.loc[past.index], weights, cfg)
            rows[day] = pd.concat(hedges)
    return pd.DataFrame(rows).T


def trading_costs(positions, cfg):
    """Cost of each resize, in % of the book, and the amount traded."""
    futures, etf = cfg["costs_bp"]["futures"], cfg["costs_bp"]["etf"]
    # One dollar of the CDX proxy means trading 1 dollar of HYG and 0.5 of IEF
    rate = {f: futures for f in cfg["hedge"]["futures"]}
    rate[cfg["hedge"]["credit"]] = 1.5 * etf
    traded = positions.diff().abs()
    traded.iloc[0] = positions.iloc[0].abs()  # opening the hedge
    # Each quarter, futures are also closed and reopened in the next contract
    is_future = positions.columns.get_level_values(1).isin(cfg["hedge"]["futures"])
    quarter = positions.index.month % 3 == 0
    traded.loc[quarter, is_future] += 2 * positions.loc[quarter, is_future].abs()
    bp = traded.mul([rate[i] for i in traded.columns.get_level_values(1)], axis=1)
    # 1 bp = 0.01%
    return bp.T.groupby(level=0).sum().T / 100, traded.T.groupby(level=0).sum().T


def daily_pnl(returns, positions, costs, weights, delay=0):
    """Daily result of the book under each hedge, in % of the book, after costs."""
    days = returns.index
    # Positions chosen at a close earn returns from the next day on
    held = positions.reindex(days).ffill().shift(1 + delay)
    start = days[days.get_loc(positions.index[0]) + 1 + delay]
    cost = costs.reindex(days).shift(1 + delay).fillna(0)
    book = returns[weights.index] @ weights
    pnl = {"Unhedged": book}
    for name in positions.columns.get_level_values(0).unique():
        h = held[name].dropna(axis=1, how="all")
        pnl[name] = book + (returns[h.columns] * h).sum(axis=1) - cost[name]
    return pd.DataFrame(pnl).loc[start:]


def removed(pnl):
    """Hedge effectiveness: the share of the unhedged variance that is removed."""
    return 1 - pnl.drop(columns="Unhedged").var() / pnl["Unhedged"].var()


def max_drawdown(pnl):
    """Largest fall of the running total from an earlier peak (starting at 0)."""
    total = pnl.cumsum()
    return (total - total.cummax().clip(lower=0)).min()


def shortfall(pnl, level=0.95):
    """Average result on the worst (1 - level) share of days."""
    return pnl.apply(lambda s: s[s <= s.quantile(1 - level)].mean())


def bootstrap(pnl, block=21, draws=2000):
    """95% range for effectiveness, resampling month-long blocks of days."""
    rng = np.random.default_rng(0)
    values = pnl.to_numpy()
    n = len(values)
    starts = rng.integers(0, n - block + 1, (draws, n // block))
    results = []
    for row in starts:
        sample = values[(row[:, None] + np.arange(block)).ravel()]
        variance = sample.var(axis=0)
        results.append(1 - variance[1:] / variance[0])
    results = pd.DataFrame(results, columns=pnl.columns[1:])
    return results


def plot_rolling(pnl):
    variance = pnl.rolling(DAYS_PER_YEAR).var().dropna()
    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    for name, color in zip(HEADLINE, [BLUE, ORANGE, AQUA]):
        ax.plot((1 - variance[name] / variance["Unhedged"]) * 100, color=color, lw=2, label=name)
    ax.set_ylim(min(0, ax.get_ylim()[0]), 100)
    ax.yaxis.set_major_formatter("{x:.0f}%")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.axhline(0, color=AXIS, lw=1)
    ax.legend(frameon=False, ncols=3, loc="lower left", fontsize=9, labelcolor=MUTED)
    ax.set_xlabel("End of each one-year period", color=MUTED, fontsize=9)
    style(ax, "Variance removed out of sample, over the past year")
    save(fig, "backtest_effectiveness.png")


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    notional = cfg["portfolio"]["notional_usd"]
    to_usd = notional / 100  # results are in percent of the book
    weights = book_weights(cfg["portfolio"])
    window = cfg["model"]["window_years"] * DAYS_PER_YEAR

    logs = pd.read_parquet(DATA / "processed" / "returns.parquet")
    pca_data = logs[cfg["model"]["pca_series"]]
    traded = [*weights.index, *cfg["hedge"]["futures"], cfg["hedge"]["credit"]]
    returns = np.expm1(logs[traded]) * 100

    positions = walk_forward(returns, pca_data, weights, cfg["hedge"], window)
    costs, amounts = trading_costs(positions, cfg)
    pnl = daily_pnl(returns, positions, costs, weights)
    pnl.to_parquet(DATA / "processed" / "backtest_pnl.parquet")
    saved = positions.copy()
    saved.columns = [f"{hedge} | {instrument}" for hedge, instrument in saved.columns]
    saved.to_parquet(DATA / "processed" / "backtest_positions.parquet")

    draws = bootstrap(pnl)
    low, high = draws.quantile(0.025), draws.quantile(0.975)
    gap = draws["Minimum-variance"] - draws["Factor-neutral"]
    effect = removed(pnl)
    years = len(pnl) / DAYS_PER_YEAR

    def usd(series):
        return (series * to_usd).map("{:,.0f}".format)

    risk = pd.DataFrame(
        {
            "Variance removed": effect.map("{:.1%}".format),
            "95% range": [f"{low[n]:.0%} to {high[n]:.0%}" for n in effect.index],
        }
    ).reindex(pnl.columns).fillna("")
    risk["Daily volatility ($)"] = usd(pnl.std())
    risk["Average loss, worst 5% of days ($)"] = usd(-shortfall(pnl))
    risk["Largest fall from a peak ($)"] = usd(-max_drawdown(pnl))

    price = pd.DataFrame(
        {
            "Average result per year ($)": usd(pnl.sum() / years),
            "Trading costs per year ($)": usd(costs.sum() / years),
            "Traded per year ($M)": (amounts.sum() / years * notional / 1e6).map("{:.1f}".format),
        }
    ).reindex(pnl.columns).fillna("")

    by_year = pnl.groupby(pnl.index.year).apply(removed)[HEADLINE]
    by_year = by_year.map("{:.0%}".format)

    fixes = pd.read_csv(DATA / "processed" / "roll_fixes.csv", parse_dates=["date"])
    late = daily_pnl(returns, positions, costs, weights, delay=1)
    checks = pd.DataFrame(
        {
            "As reported": effect,
            "Without replaced futures days": removed(pnl[~pnl.index.isin(fixes["date"])]),
            "Trading one day late": removed(late),
            "Without March 2020": removed(pnl.drop(pnl.loc["2020-03"].index)),
        }
    ).map("{:.1%}".format)

    plot_rolling(pnl)
    sections = [
        "# Walk-forward backtest",
        f"Daily results from {pnl.index[0].date()} to {pnl.index[-1].date()}, "
        f"{len(positions)} monthly resizes. Written by `src/backtest.py`; run it again "
        "instead of editing this file.",
        "Every hedge is sized on the past two years only and held for the next month, so "
        "these results are out of sample. They are after trading costs, which are "
        f"assumptions: {cfg['costs_bp']['futures']} bp for futures and "
        f"{cfg['costs_bp']['etf']} bp for ETFs, including a quarterly roll of the futures.",
        "## Risk removed",
        table(risk.reset_index(names="Hedge")),
        "The 95% range comes from resampling month-long blocks of days. For "
        "minimum-variance minus factor-neutral, the range is "
        f"{gap.quantile(0.025) * 100:+.1f} to {gap.quantile(0.975) * 100:+.1f} "
        "percentage points.",
        "![Effectiveness](figures/backtest_effectiveness.png)",
        "## Variance removed by calendar year",
        table(by_year.reset_index(names="Year")),
        "## What the hedges cost",
        table(price.reset_index(names="Hedge")),
        "The average result is measured less reliably than the risk: it depends on how "
        "markets rose or fell in this period, and Yahoo's futures series are not built "
        "for measuring long-run returns.",
        "## Robustness",
        "Variance removed under other choices.",
        table(checks.reset_index(names="Hedge")),
        "The CDX proxy is built from HYG, which the book also holds, so the \"+ CDX "
        "proxy\" versions look better than a real CDX hedge would.",
    ]
    (REPORTS / "backtest.md").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline="\n"
    )
    print("saved reports/backtest.md, a chart and the daily results")


if __name__ == "__main__":
    main()
