"""Test the hedges on bad days and in stress periods. Writes reports/tail_risk.md.

Usage, from the project folder (run src/backtest.py first):
    .venv\\Scripts\\python.exe src\\tail_risk.py

Uses the walk-forward results, so every hedge was sized before the days it is
tested on.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

from backtest import HEADLINE, max_drawdown, removed
from exposures import book_weights
from factors import AXIS, BLUE, DATA, INK, REPORTS, ROOT, save, style
from hedging import minimum_variance
from quality import table

PERIOD_NAMES = {
    "covid_2020": "Covid crash",
    "rate_shock_2022": "Rate shock",
    "regional_banks_2023": "Regional banks",
}


def var_es(pnl, level):
    """Historical VaR and Expected Shortfall, as positive losses.

    VaR: the loss exceeded on only (1 - level) of days. ES: the average of those.
    """
    cutoff = pnl.quantile(1 - level)
    return -cutoff, -pnl.apply(lambda s: s[s <= cutoff[s.name]].mean())


def compare_regimes(book, futures, stressed):
    """Book betas to the futures on calm and stressed days, and their difference.

    One regression with separate slopes for stressed days, Newey-West errors.
    """
    flag = stressed.astype(float)
    extra = futures.mul(flag, axis=0).add_suffix(" extra")
    x = pd.concat([futures, extra, flag.rename("stressed")], axis=1)
    fit = sm.OLS(book, sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    calm = fit.params[futures.columns]
    change = fit.params[extra.columns].set_axis(futures.columns)
    return pd.DataFrame(
        {
            "calm": calm,
            "stressed": calm + change,
            "t": fit.tvalues[extra.columns].set_axis(futures.columns),
        }
    )


def plot_stress(totals):
    fig, axes = plt.subplots(1, len(totals.columns), figsize=(11, 3.2), sharey=True, layout="constrained")
    low, high = min(totals.min().min(), 0), max(totals.max().max(), 0)
    span = high - low
    for ax, period in zip(axes, totals.columns):
        values = totals[period]
        ax.barh(values.index, values, height=0.5, color=BLUE)
        ax.axvline(0, color=AXIS, lw=1)
        for i, value in enumerate(values):
            side = -1 if value < 0 else 1
            ax.text(
                value + side * 0.02 * span, i, f"{value / 1000:+,.0f}K",
                ha="right" if value < 0 else "left", va="center", color=INK, fontsize=9,
            )
        ax.set_xlim(low - 0.25 * span, high + 0.25 * span)
        ax.set_xticks([])
        style(ax, period)
        ax.spines["bottom"].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("Total gain or loss in each stress period, in dollars", x=0.01, ha="left", fontsize=11, color=INK)
    save(fig, "stress_periods.png")


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    notional = cfg["portfolio"]["notional_usd"]
    to_usd = notional / 100  # results are in percent of the book
    weights = book_weights(cfg["portfolio"])
    pnl = pd.read_parquet(DATA / "processed" / "backtest_pnl.parquet")

    def usd(series):
        return (series * to_usd).round().map("{:,.0f}".format)

    # Bad days
    tail = {}
    for level in cfg["model"]["var_levels"]:
        var, es = var_es(pnl, level)
        tail[f"{level:.0%} VaR ($)"] = usd(var)
        tail[f"{level:.0%} ES ($)"] = usd(es)
        tail[f"{level:.0%} ES cut"] = (1 - es / es["Unhedged"]).map("{:.0%}".format)
    tail = pd.DataFrame(tail)
    tail.loc["Unhedged", [c for c in tail if c.endswith("cut")]] = ""

    # Stress periods
    stress, totals = [], {}
    for key, (start, end) in cfg["stress_periods"].items():
        part = pnl.loc[start:end]
        rows = pd.DataFrame(
            {
                "Total ($)": usd(part.sum()),
                "Worst day ($)": usd(part.min()),
                "Largest fall ($)": usd(-part.apply(max_drawdown)),
                "Variance removed": removed(part).map("{:.0%}".format),
            }
        ).reindex(pnl.columns).fillna("")
        title = f"{PERIOD_NAMES[key]}, {part.index[0]:%b %Y}"
        if part.index[0].month != part.index[-1].month:
            title = f"{PERIOD_NAMES[key]}, {part.index[0]:%b}-{part.index[-1]:%b %Y}"
        stress.append(
            f"### {title}\n\n{len(part)} trading days.\n\n"
            + table(rows.reset_index(names="Hedge"))
        )
        totals[title] = part.sum()[["Unhedged", *HEADLINE]] * to_usd
    plot_stress(pd.DataFrame(totals))

    # Calm against stressed markets, by the previous day's VIX close
    vix = pd.read_parquet(DATA / "processed" / "prices.parquet")["^VIX"].shift(1)
    limit = cfg["model"]["stress_vix"]
    logs = pd.read_parquet(DATA / "processed" / "returns.parquet")
    simple = np.expm1(logs[[*weights.index, *cfg["hedge"]["futures"]]]) * 100
    book = simple[weights.index] @ weights
    futures = simple[cfg["hedge"]["futures"]]
    stressed = vix.reindex(simple.index) > limit
    regimes = compare_regimes(book, futures, stressed)
    hedge_table = pd.DataFrame(
        {
            "Calm days ($)": (-regimes["calm"] * notional).map("{:+,.0f}".format),
            "Stressed days ($)": (-regimes["stressed"] * notional).map("{:+,.0f}".format),
            "t-stat of the difference": regimes["t"].map("{:+.1f}".format),
        }
    )

    # What it costs to enter stressed days with the calm-day hedge
    b, f = book[stressed], futures[stressed]
    wrong = minimum_variance(book[~stressed], futures[~stressed])
    right = minimum_variance(b, f)
    with_wrong = 1 - (b + f @ wrong).var() / b.var()
    with_right = 1 - (b + f @ right).var() / b.var()

    day_type = stressed.reindex(pnl.index)
    by_regime = pd.DataFrame(
        {
            f"Calm ({(~day_type).sum():,} days)": removed(pnl[~day_type]),
            f"Stressed ({day_type.sum():,} days)": removed(pnl[day_type]),
        }
    ).map("{:.1%}".format)

    sections = [
        "# Tail risk and stress tests",
        f"Walk-forward results from {pnl.index[0].date()} to {pnl.index[-1].date()}, after "
        "trading costs. Written by `src/tail_risk.py`; run it again instead of editing "
        "this file.",
        "## Bad days",
        "VaR is the daily loss exceeded on only 5% or 1% of days. Expected Shortfall (ES) "
        "is the average loss on those days. Both use the actual history, with no model. "
        f"The 99% figures rest on about {len(pnl) * 0.01:.0f} days.",
        table(tail.reset_index(names="Hedge")),
        "## Stress periods",
        "\"Largest fall\" is from a peak within the period.",
        "![Stress periods](figures/stress_periods.png)",
        *stress,
        "## Calm against stressed markets",
        f"A day is stressed when VIX closed above {limit} the day before. Variance removed "
        "by the walk-forward hedges on each type of day:",
        table(by_regime.reset_index(names="Hedge")),
        "The futures positions that would have minimized the variance on each type of day, "
        f"from {simple.index[0].date()}. These are measured after the fact.",
        table(hedge_table.reset_index(names="Future")),
        f"On stressed days, the calm-day hedge removes {with_wrong:.1%} of the variance; the "
        f"best possible fixed hedge for those days removes {with_right:.1%}.",
    ]
    (REPORTS / "tail_risk.md").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline="\n"
    )
    print("saved reports/tail_risk.md and reports/figures/stress_periods.png")


if __name__ == "__main__":
    main()
