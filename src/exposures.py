"""Measure factor exposures and write reports/exposures.md.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\exposures.py

Each instrument's return is regressed on the three factors. The factors are scaled
to a standard deviation of 1, so a beta is the average return, in percent, on a day
when the factor moves by one standard deviation.

These results describe a period after the fact. The backtest must estimate
exposures on past data only.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml
from matplotlib.colors import LinearSegmentedColormap

from factors import DATA, DAYS_PER_YEAR, INK, MUTED, NAMES, REPORTS, ROOT, fit_pca, save
from quality import table

DIVERGING = LinearSegmentedColormap.from_list("d", ["#ec4647", "#efefef", "#257de0"])
FACTORS = list(NAMES)


def book_weights(portfolio):
    """Weight of each ETF: the asset-class weight times the ETF's split."""
    weights = {}
    for part, share in portfolio["weights"].items():
        for ticker, split in portfolio["holdings"][part].items():
            weights[ticker] = weights.get(ticker, 0) + share * split
    weights = pd.Series(weights)
    if not np.isclose(weights.sum(), 1):
        raise ValueError(f"Book weights sum to {weights.sum():.4f}, not 1")
    return weights


def factor_scores(data):
    """Daily factor values, each scaled to a standard deviation of 1."""
    loadings, _, mean, std = fit_pca(data)
    scores = ((data - mean) / std) @ loadings[FACTORS]
    return scores / scores.std()


def regress(returns, scores):
    """Regress each column on the factors, with Newey-West errors."""
    betas, tstats, r2, residuals = {}, {}, {}, {}
    for name, series in returns.items():
        y = series.dropna()
        x = sm.add_constant(scores.loc[y.index])
        result = sm.OLS(y, x).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
        betas[name] = result.params[FACTORS]
        tstats[name] = result.tvalues[FACTORS]
        r2[name] = result.rsquared
        residuals[name] = result.resid
    return (
        pd.DataFrame(betas).T,
        pd.DataFrame(tstats).T,
        pd.Series(r2),
        pd.DataFrame(residuals),
    )


def book_risk(betas, residuals, scores, weights):
    """Split the book's variance into factor parts and the unexplained rest."""
    beta = weights @ betas.loc[weights.index]
    factor_variance = beta**2 * scores.var()  # the factors are uncorrelated
    # Uses the combined residual, so links between the residuals are counted
    rest = (residuals[weights.index] @ weights).var()
    parts = pd.concat([factor_variance, pd.Series({"Unexplained": rest})])
    return beta, parts


def plot_heatmap(betas):
    betas = betas.round(2) + 0.0  # avoids showing "-0.00"
    limit = betas.abs().max().max()
    fig, ax = plt.subplots(figsize=(6.5, 8), layout="constrained")
    ax.imshow(betas, cmap=DIVERGING, vmin=-limit, vmax=limit, aspect="auto")
    for i, row in enumerate(betas.to_numpy()):
        for j, value in enumerate(row):
            color = "white" if abs(value) > 0.75 * limit else INK
            ax.text(j, i, f"{value:+.2f}", ha="center", va="center", color=color, fontsize=9)
    ax.set_xticks(range(len(FACTORS)), [f"{f}\n{NAMES[f]}" for f in FACTORS])
    ax.set_yticks(range(len(betas)), betas.index)
    ax.set_xticks(np.arange(-0.5, len(FACTORS)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(betas)), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", colors=MUTED, length=0)
    ax.spines[:].set_visible(False)
    fig.suptitle(
        "Return in % when each driver moves by one standard deviation",
        x=0.01, ha="left", fontsize=11, color=INK, fontweight="bold",
    )
    save(fig, "beta_heatmap.png")


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    notional = cfg["portfolio"]["notional_usd"]
    weights = book_weights(cfg["portfolio"])
    window = cfg["model"]["window_years"] * DAYS_PER_YEAR

    logs = pd.read_parquet(DATA / "processed" / "returns.parquet")
    data = logs[cfg["model"]["pca_series"]].dropna()
    # Dollar gains add up in simple returns, not log returns. In percent.
    groups = ["equity", "rates", "credit", "futures"]
    tickers = [t for g in groups for t in cfg["tickers"][g]] + ["CDX_PROXY_FIXED"]
    returns = np.expm1(logs[tickers]) * 100

    # Full history, then the latest window with its own PCA
    results = {}
    for label, days in {"Full history": len(data), "Latest two years": window}.items():
        sample = data.tail(days)
        scores = factor_scores(sample)
        betas, tstats, r2, residuals = regress(returns.loc[sample.index], scores)
        beta, parts = book_risk(betas, residuals, scores, weights)
        book = returns.loc[sample.index, weights.index] @ weights
        if not np.isclose(parts.sum(), book.var()):
            raise RuntimeError("The risk split does not add up to the book's variance")
        # Direct check that does not depend on what the components mean
        markets = returns.loc[sample.index, ["SPY", "IEF"]]
        direct = sm.OLS(book, sm.add_constant(markets)).fit()
        results[label] = dict(
            direct=direct.params[["SPY", "IEF"]] * markets.std(), direct_r2=direct.rsquared,
            betas=betas, tstats=tstats, r2=r2, beta=beta, parts=parts,
            volatility=book.std(), start=sample.index[0].date(),
        )

    full = results["Full history"]
    plot_heatmap(full["betas"])

    shown = (full["betas"].round(2) + 0.0).map("{:+.2f}".format)
    shown = shown.mask(full["tstats"].abs() < 2, shown + " (n.s.)")
    shown["R2"] = full["r2"].map("{:.2f}".format)
    in_pca = [t in data.columns for t in shown.index]
    shown.insert(0, "In PCA", np.where(in_pca, "yes", "no"))

    def dollars(value):
        return f"{value:+,.0f}"

    to_usd = notional / 100  # betas are in percent
    held = full["betas"].loc[weights.index].mul(weights, axis=0) * to_usd
    held.loc["**Book**"] = held.sum()
    held = held.map(dollars)
    held.insert(0, "Position ($)", [f"{w * notional:,.0f}" for w in [*weights, 1]])

    comparison, plain = {}, {}
    for label, res in results.items():
        shares = res["parts"] / res["parts"].sum()
        column = {f"{f} exposure ($)": dollars(res["beta"][f] * to_usd) for f in FACTORS}
        column["Daily volatility ($)"] = f"{res['volatility'] * to_usd:,.0f}"
        for part, share in shares.items():
            name = f"{part} {NAMES[part]}" if part in NAMES else part
            column[f"Risk from: {name}"] = f"{share:.1%}"
        header = f"{label} (from {res['start']})"
        comparison[header] = column
        plain[header] = {
            "Typical SPY move ($)": dollars(res["direct"]["SPY"] * to_usd),
            "Typical IEF move ($)": dollars(res["direct"]["IEF"] * to_usd),
            "R2": f"{res['direct_r2']:.2f}",
        }

    sections = [
        "# Factor exposures",
        f"Daily data through {data.index[-1].date()}. Written by `src/exposures.py`; "
        "run it again instead of editing this file. These results describe the past "
        "and are not used directly for hedging.",
        "## Exposure of each instrument",
        "Average return in percent when a driver moves by one standard deviation, full "
        "history. (n.s.) = not statistically significant (|t| < 2, Newey-West errors "
        "with 5 lags). R2 is the share of the instrument's variance that the three "
        "drivers explain. It is flattered for series that are themselves PCA inputs.",
        table(shown.reset_index(names="Instrument")),
        "![Beta heatmap](figures/beta_heatmap.png)",
        f"## The ${notional / 1e6:.0f}M book, by holding",
        "Dollar gain or loss when a driver moves up by one standard deviation, full "
        "history. Weights are held constant, as if rebalanced daily.",
        table(held.reset_index(names="Holding")),
        "## Where the book's risk comes from",
        "The latest two years use their own PCA, so the size of a one-standard-deviation "
        "move differs between the columns. Unexplained risk is what the three drivers "
        "miss, including links between the holdings' leftover returns.",
        table(pd.DataFrame(comparison).reset_index(names="Measure")),
        "### Direct check with SPY and IEF",
        "Components can change meaning between periods, which moves risk from one to "
        "another. This table regresses the book on SPY and IEF instead: the dollar "
        "effect of a one-standard-deviation rise in one, holding the other constant.",
        table(pd.DataFrame(plain).reset_index(names="Measure")),
    ]
    (REPORTS / "exposures.md").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline="\n"
    )
    print("saved reports/exposures.md and reports/figures/beta_heatmap.png")


if __name__ == "__main__":
    main()
