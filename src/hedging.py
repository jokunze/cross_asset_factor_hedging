"""Build three hedges for the book and write reports/hedging.md.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\hedging.py

A hedge is a set of positions, each a fraction of the book's value: -0.5 means
selling $5M of the instrument against a $10M book.

The report sizes the hedges and measures them on the same two years, so its
results are flattering. The backtest calls size_hedges() on past data only.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

from exposures import book_weights, factor_scores
from factors import BLUE, DATA, DAYS_PER_YEAR, INK, NAMES, REPORTS, ROOT, save, style
from quality import table

# Dollar value of one full price point, from the CME contract definitions
POINT_VALUE = {"ES=F": 50, "ZN=F": 1000, "ZB=F": 1000}


def betas(returns, scores):
    """Factor betas of each column (plain least squares, factors have unit variance)."""
    x = np.column_stack([np.ones(len(scores)), scores])
    solution = np.linalg.lstsq(x, returns.to_numpy(), rcond=None)[0]
    return pd.DataFrame(solution[1:].T, returns.columns, scores.columns)


def factor_neutral(book, instruments, scores, ridge):
    """Positions h that minimize |b + B'h|^2 + ridge x |h|^2.

    b holds the book's factor betas and B those of the hedge instruments.
    """
    b = betas(book.to_frame("book"), scores).loc["book"].to_numpy()
    B = betas(instruments, scores).to_numpy()
    h = -np.linalg.solve(B @ B.T + ridge * np.eye(len(B)), B @ b)
    return pd.Series(h, instruments.columns)


def minimum_variance(book, instruments):
    """Positions that minimize the variance of book + hedge."""
    cov = instruments.cov()
    h = -np.linalg.solve(cov, instruments.apply(lambda s: s.cov(book)))
    return pd.Series(h, instruments.columns)


def size_hedges(returns, pca_data, weights, cfg):
    """Size every hedge from the data given. Pass past data only in a backtest."""
    book = returns[weights.index] @ weights
    scores = factor_scores(pca_data)
    futures = returns[cfg["futures"]]
    with_credit = returns[[*cfg["futures"], cfg["credit"]]]
    ridge = cfg["ridge"]
    return {
        "Simple (ES only)": minimum_variance(book, returns[cfg["naive"]]),
        "Factor-neutral": factor_neutral(book, futures, scores, ridge),
        "Minimum-variance": minimum_variance(book, futures),
        "Factor-neutral + CDX proxy": factor_neutral(book, with_credit, scores, ridge),
        "Minimum-variance + CDX proxy": minimum_variance(book, with_credit),
    }


def plot_volatility(volatility):
    fig, ax = plt.subplots(figsize=(8, 3.6), layout="constrained")
    ax.barh(volatility.index, volatility, height=0.5, color=BLUE)
    for i, value in enumerate(volatility):
        ax.text(value + 600, i, f"${value:,.0f}", va="center", color=INK, fontsize=9)
    ax.set_xlim(0, volatility.max() * 1.15)
    ax.set_xticks([])
    ax.invert_yaxis()
    style(ax, "Typical daily swing of the book, same two years used for sizing")
    ax.spines["bottom"].set_visible(False)
    save(fig, "hedge_volatility.png")


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    notional = cfg["portfolio"]["notional_usd"]
    weights = book_weights(cfg["portfolio"])
    window = cfg["model"]["window_years"] * DAYS_PER_YEAR
    to_usd = notional / 100  # returns are in percent

    logs = pd.read_parquet(DATA / "processed" / "returns.parquet").tail(window)
    pca_data = logs[cfg["model"]["pca_series"]]
    traded = [*weights.index, *cfg["hedge"]["futures"], cfg["hedge"]["credit"], "IEF"]
    returns = np.expm1(logs[traded]) * 100

    hedges = size_hedges(returns, pca_data, weights, cfg["hedge"])
    book = returns[weights.index] @ weights
    pnl = {"Unhedged": book}
    for name, h in hedges.items():
        pnl[name] = book + returns[h.index] @ h
    pnl = pd.DataFrame(pnl)

    volatility = pnl.std() * to_usd
    effectiveness = 1 - pnl.var() / book.var()
    exposure = betas(pnl, factor_scores(pca_data)) * to_usd
    markets = returns[["SPY", "IEF"]]
    direct = pd.DataFrame(
        {
            name: sm.OLS(y, sm.add_constant(markets)).fit().params[["SPY", "IEF"]]
            * markets.std() * to_usd
            for name, y in pnl.items()
        }
    ).T

    plot_volatility(volatility)

    def usd(value):
        return "" if pd.isna(value) else f"{round(value) + 0:+,}"

    positions = (pd.DataFrame(hedges).T * notional).map(lambda v: usd(v))
    positions = positions[[*cfg["hedge"]["futures"], cfg["hedge"]["credit"]]]

    raw = pd.read_parquet(DATA / "raw" / "yahoo.parquet")
    last = raw.sort_values("date").groupby("ticker")["close"].last()
    contracts = pd.DataFrame(
        {
            f: {n: h[f] * notional / (last[f] * POINT_VALUE[f]) for n, h in hedges.items() if f in h}
            for f in cfg["hedge"]["futures"]
        }
    ).reindex(hedges)
    contracts = contracts.map(lambda v: "" if pd.isna(v) else f"{round(v):+d}")

    results = pd.DataFrame(
        {
            "Daily volatility ($)": volatility.map("{:,.0f}".format),
            "Variance removed": effectiveness.map("{:.1%}".format),
            **{f"{f} left ($)": exposure[f].map(usd) for f in NAMES},
            "SPY move left ($)": direct["SPY"].map(usd),
            "IEF move left ($)": direct["IEF"].map(usd),
        }
    )
    sections = [
        "# Hedges for the sample book",
        f"Sized and measured on {logs.index[0].date()} to {logs.index[-1].date()}. "
        "Written by `src/hedging.py`; run it again instead of editing this file.",
        "**These results are in-sample:** the same two years were used to size the hedges "
        "and to measure them, before trading costs. They are an upper limit, not a "
        "forecast. The walk-forward backtest is the fair test.",
        "## Results",
        "\"Left\" columns show the dollar effect of a one-standard-deviation rise that "
        "remains after hedging.",
        table(results.reset_index(names="Hedge")),
        "![Volatility](figures/hedge_volatility.png)",
        "## Positions in dollars",
        "Negative means sold short. One dollar of the CDX proxy is one dollar of HYG "
        "held against 0.5 dollars of IEF sold short.",
        table(positions.reset_index(names="Hedge")),
        "## Positions in futures contracts",
        "Rounded, at the last raw price: "
        + ", ".join(f"{f} {last[f]:,.2f} x ${v:,}" for f, v in POINT_VALUE.items())
        + ".",
        table(contracts.reset_index(names="Hedge")),
        "## Limitation of the CDX proxy",
        "The proxy is built from HYG, which the book also holds. Selling it partly just "
        "cancels that position, so the \"+ CDX proxy\" versions look better than a real "
        "CDX hedge would. The futures-only versions are the headline results.",
    ]
    (REPORTS / "hedging.md").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline="\n"
    )
    print("saved reports/hedging.md and reports/figures/hedge_volatility.png")


if __name__ == "__main__":
    main()
