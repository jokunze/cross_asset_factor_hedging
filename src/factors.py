"""Find the shared risk drivers with PCA and write reports/factors.md.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\factors.py

The full-history PCA only describes the data. Anything used for hedging must call
fit_pca() on past data inside each window, so that nothing looks ahead.
"""

import io
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

from quality import table

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

DAYS_PER_YEAR = 252
# Names given after looking at the loadings and correlations in the report
NAMES = {"PC1": "Risk-on/off", "PC2": "Interest rates", "PC3": "Sector rotation"}
# A PCA sign is arbitrary, so each component is flipped to load positively here
ANCHORS = {"PC1": "SPY", "PC2": "IEF", "PC3": "XLU"}

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def fit_pca(returns):
    """PCA on standardized returns. Returns loadings, variance shares, mean, std."""
    mean, std = returns.mean(), returns.std()
    values, vectors = np.linalg.eigh(((returns - mean) / std).cov())
    order = np.argsort(values)[::-1]
    names = [f"PC{i + 1}" for i in range(len(order))]
    loadings = pd.DataFrame(vectors[:, order], returns.columns, names)
    shares = pd.Series(values[order] / values.sum(), names)
    for name, anchor in ANCHORS.items():
        if loadings.loc[anchor, name] < 0:
            loadings[name] *= -1
    return loadings, shares, mean, std


def read_french(filename):
    """Read a Ken French daily file; values are in percent."""
    with zipfile.ZipFile(DATA / "raw" / filename) as archive:
        lines = archive.read(archive.namelist()[0]).decode("latin1").splitlines()
    header = next(line for line in lines if line.startswith(","))
    rows = [line for line in lines if line.split(",")[0].strip().isdigit()]
    data = pd.read_csv(io.StringIO("\n".join([header, *rows])), index_col=0)
    data.index = pd.to_datetime(data.index.astype(str), format="%Y%m%d")
    data.columns = data.columns.str.strip()
    return data.mask(data <= -99)  # the files mark missing values this way


def rolling_pca(returns, window, target, reference):
    """Refit at each month end on the past window and compare with the full history.

    Similarity is the absolute cosine between loadings: 1 = same driver, 0 = unrelated.
    """
    month_ends = returns.index.to_series().groupby(returns.index.to_period("M")).last()
    rows = {}
    for day in month_ends:
        past = returns.loc[:day].tail(window)
        if len(past) < window:
            continue
        loadings, shares, _, _ = fit_pca(past)
        row = {f"similarity_{n}": abs(loadings[n] @ reference[n]) for n in NAMES}
        row["top3_share"] = shares.iloc[:3].sum()
        row["components_needed"] = int((shares.cumsum() < target).sum()) + 1
        row["ief_on_pc1"] = loadings.loc["IEF", "PC1"]
        rows[day] = row
    return pd.DataFrame.from_dict(rows, orient="index")


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, length=0)
    ax.set_axisbelow(True)


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150, facecolor="white")
    plt.close(fig)


def plot_variance(shares, target):
    top = shares.cumsum().iloc[:8] * 100
    fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
    ax.bar(top.index, top, width=0.4, color=BLUE)
    for i, value in enumerate(top):
        ax.text(i, value - 5, f"{value:.0f}%", ha="center", color="white", fontsize=9)
    ax.axhline(target * 100, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=0)
    ax.text(-0.45, target * 100 + 1.5, f"Target {target:.0%}", color=MUTED, fontsize=9)
    ax.set_ylim(0, 105)
    ax.set_yticks([])
    style(ax, "Share of variance explained, adding one component at a time")
    save(fig, "variance_explained.png")


def plot_loadings(loadings, shares):
    fig, axes = plt.subplots(1, 3, figsize=(10, 5), sharey=True, layout="constrained")
    for ax, name in zip(axes, NAMES):
        ax.barh(loadings.index, loadings[name], height=0.6, color=BLUE)
        ax.axvline(0, color=AXIS, lw=1)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_xlim(-0.8, 0.8)
        ax.set_xticks([-0.5, 0, 0.5])
        style(ax, f"{name}: {NAMES[name]} ({shares[name]:.0%})")
        ax.spines["bottom"].set_visible(False)
    axes[0].invert_yaxis()
    fig.supxlabel("Loading: how strongly each series moves with the driver", color=MUTED, fontsize=9)
    save(fig, "loadings.png")


def plot_stability(rolling, target):
    fig, axes = plt.subplots(3, 1, figsize=(9, 8.5), sharex=True, layout="constrained")
    colors = dict(zip(NAMES, [BLUE, ORANGE, AQUA]))
    for name, color in colors.items():
        axes[0].plot(rolling[f"similarity_{name}"], color=color, lw=2, label=f"{name} {NAMES[name]}")
    axes[0].set_ylim(-0.2, 1.05)
    axes[0].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1])
    axes[0].legend(frameon=False, ncols=3, loc="lower left", fontsize=9, labelcolor=MUTED)
    style(axes[0], "Similarity to the full-history driver (1 = identical)")

    axes[1].plot(rolling["top3_share"] * 100, color=BLUE, lw=2)
    axes[1].axhline(target * 100, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=1)
    axes[1].text(rolling.index[0], target * 100 + 0.5, f"Target {target:.0%}", color=MUTED, fontsize=9)
    axes[1].yaxis.set_major_formatter("{x:.0f}%")
    style(axes[1], "Variance explained by the first three components")

    axes[2].plot(rolling["ief_on_pc1"], color=BLUE, lw=2)
    axes[2].axhline(0, color=AXIS, lw=1)
    style(axes[2], "Loading of Treasuries (IEF) on PC1: below 0, they offset equity risk")
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.8)
    axes[2].set_xlabel("End of each two-year window", color=MUTED, fontsize=9)
    save(fig, "stability.png")


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["model"]
    target = cfg["variance_target"]
    returns = pd.read_parquet(DATA / "processed" / "returns.parquet")
    data = returns[cfg["pca_series"]].dropna()

    loadings, shares, mean, std = fit_pca(data)
    needed = int((shares.cumsum() < target).sum()) + 1
    scores = ((data - mean) / std) @ loadings[list(NAMES)]

    # What each component moves with
    economic = pd.DataFrame(
        {
            "SPY": returns["SPY"],
            "10Y yield": returns["dDGS10"],
            "2s10s slope": returns["dDGS10"] - returns["dDGS2"],
            "CDX proxy": returns["CDX_PROXY_FIXED"],
            "VIX": returns["dVIX"],
            "XLU minus QQQ": returns["XLU"] - returns["QQQ"],
        }
    )
    links = pd.DataFrame({n: economic.corrwith(scores[n]) for n in NAMES})

    # Ken French check, with autocorrelation-robust (Newey-West) errors
    french = read_french("french_5factors_daily.zip").drop(columns="RF")
    french = french.join(read_french("french_momentum_daily.zip"), how="inner")
    both = scores.join(french, how="inner").dropna()

    def fit(name, factors):
        x = sm.add_constant(both[factors])
        return sm.OLS(both[name], x).fit(cov_type="HAC", cov_kwds={"maxlags": 5})

    market = {n: fit(n, ["Mkt-RF"]) for n in NAMES}
    all_six = {n: fit(n, list(french.columns)) for n in NAMES}

    rolling = rolling_pca(data, cfg["window_years"] * DAYS_PER_YEAR, target, loadings)

    plot_variance(shares, target)
    plot_loadings(loadings, shares)
    plot_stability(rolling, target)

    variance = pd.DataFrame(
        {
            "Component": shares.index[:6],
            "Share": shares.iloc[:6].map("{:.1%}".format),
            "Cumulative": shares.cumsum().iloc[:6].map("{:.1%}".format),
        }
    )
    link_table = links.map("{:+.2f}".format).reset_index(names="Correlation with")
    check = pd.DataFrame(
        {
            "Component": list(NAMES),
            "R2, market only": [f"{market[n].rsquared:.2f}" for n in NAMES],
            "Market t-stat": [f"{market[n].tvalues['Mkt-RF']:.1f}" for n in NAMES],
            "R2, all six factors": [f"{all_six[n].rsquared:.2f}" for n in NAMES],
        }
    )
    stability = pd.DataFrame(
        [
            {
                "Component": f"{n} {NAMES[n]}",
                "Median similarity": f"{rolling[f'similarity_{n}'].median():.2f}",
                "Lowest": f"{rolling[f'similarity_{n}'].min():.2f}",
                "Lowest in window ending": rolling[f"similarity_{n}"].idxmin().date(),
            }
            for n in NAMES
        ]
    )
    counts = rolling["components_needed"].value_counts().sort_index()
    sections = [
        "# Shared risk drivers",
        f"Daily data, {data.index[0].date()} to {data.index[-1].date()}, "
        f"{data.shape[1]} series. Written by `src/factors.py`; run it again instead of "
        "editing this file. The full-history results describe the data and are not "
        "used for hedging.",
        "## How many drivers",
        f"{needed} components pass the {target:.0%} target.",
        table(variance),
        "![Variance explained](figures/variance_explained.png)",
        "## What they are",
        "![Loadings](figures/loadings.png)",
        "Correlation of each component with familiar market moves. SPY, VIX, XLU and "
        "QQQ are also PCA inputs, so their correlations are high partly by construction.",
        table(link_table),
        "## Check against Ken French factors",
        f"Regressions through {both.index[-1].date()}, Newey-West errors with 5 lags. "
        "The six factors are the market, size, value, profitability, investment and "
        "momentum.",
        table(check),
        "## Stability",
        f"PCA refitted each month on the past {cfg['window_years']} years "
        f"({len(rolling)} windows).",
        table(stability),
        "Components needed to reach the target: "
        + ", ".join(f"{k} in {v} windows" for k, v in counts.items())
        + ".",
        "![Stability](figures/stability.png)",
    ]
    (REPORTS / "factors.md").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{needed} components explain {shares.iloc[:needed].sum():.1%}")
    print("saved reports/factors.md and 3 charts in reports/figures")


if __name__ == "__main__":
    main()
