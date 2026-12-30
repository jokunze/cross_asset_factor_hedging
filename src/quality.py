"""Check the raw data and write reports/data_quality.md. Changes no data.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\quality.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "reports" / "data_quality.md"

# Each future, its matching ETF, and the days of Mar/Jun/Sep/Dec around the
# contract switch. The windows were chosen by looking at where the gaps cluster.
PAIRS = [
    ("ES=F", "SPY", (15, 24)),
    ("NQ=F", "QQQ", (15, 24)),
    ("ZN=F", "IEF", (19, 23)),
    ("ZB=F", "TLT", (19, 23)),
]
GAP_LIMIT = 5  # flag gaps larger than this many robust standard deviations


def table(df):
    """Format a DataFrame as a Markdown table."""
    rows = [list(df.columns), ["---"] * df.shape[1], *df.values.tolist()]
    return "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in rows)


def largest_moves(moves, unit, n=3):
    top = moves[moves.abs().nlargest(n).index]
    return ", ".join(f"{v:+.1f}{unit} ({d.date()})" for d, v in top.items())


def coverage(levels, moves, nyse, unit):
    """One row per series: dates, gaps against the NYSE calendar, largest moves."""
    rows = []
    for name in levels.columns:
        days = levels[name].dropna().index
        expected = nyse[(nyse >= days[0]) & (nyse <= days[-1])]
        rows.append(
            {
                "Series": name,
                "Start": days[0].date(),
                "End": days[-1].date(),
                "Days": len(days),
                "Missing NYSE days": len(expected.difference(days)),
                "Extra days": len(days.difference(nyse)),
                "Largest moves": largest_moves(moves[name].dropna(), unit),
            }
        )
    return pd.DataFrame(rows)


def futures_gaps(returns, future, etf, window):
    """Daily gap = futures return - beta x ETF return, in percentage points.

    Beta uses the full sample. That is fine for describing the data, but it must
    not be reused in the backtest, where it would look ahead.
    """
    pair = returns[[future, etf]].dropna()
    beta = (pair[future] * pair[etf]).sum() / (pair[etf] ** 2).sum()
    gap = pair[future] - beta * pair[etf]
    # Median-based spread, so the jumps themselves do not inflate the threshold
    spread = 1.4826 * (gap - gap.median()).abs().median()
    out = pd.DataFrame({"future": pair[future], "etf": pair[etf], "gap": gap})
    out["flagged"] = gap.abs() > GAP_LIMIT * spread
    out["in_window"] = (gap.index.month % 3 == 0) & (
        (gap.index.day >= window[0]) & (gap.index.day <= window[1])
    )
    return beta, GAP_LIMIT * spread, out


def main():
    yahoo = pd.read_parquet(RAW / "yahoo.parquet")
    fred = pd.read_parquet(RAW / "fred.parquet")

    prices = yahoo.pivot(index="date", columns="ticker", values="adj_close")
    prices = prices[yahoo["ticker"].unique()]
    rates = fred.pivot(index="date", columns="series", values="value")
    rates = rates[fred["series"].unique()]
    nyse = prices["SPY"].dropna().index  # SPY trades on every NYSE day

    # Each series is compared with its own previous observation
    vix = prices[["^VIX"]]
    prices = prices.drop(columns="^VIX")
    returns = prices.apply(lambda s: s.dropna().pct_change() * 100)
    vix_moves = vix.apply(lambda s: s.dropna().diff())
    rate_moves = rates.apply(lambda s: s.dropna().diff() * 100)

    duplicates = int(
        yahoo.duplicated(["date", "ticker"]).sum()
        + fred.duplicated(["date", "series"]).sum()
    )
    bad_prices = int((yahoo["close"] <= 0).sum())

    summary, details = [], []
    aligned = prices.loc[nyse].pct_change(fill_method=None) * 100
    for future, etf, window in PAIRS:
        beta, limit, gaps = futures_gaps(aligned, future, etf, window)
        flagged = gaps[gaps["flagged"]]
        inside = int(flagged["in_window"].sum())
        summary.append(
            {
                "Pair": f"{future} vs {etf}",
                "Beta": f"{beta:.2f}",
                "Flag if gap exceeds": f"{limit:.2f}",
                "Flagged days": len(flagged),
                "In roll window": inside,
                "Outside": len(flagged) - inside,
                "Window's share of all days": f"{gaps['in_window'].mean():.0%}",
            }
        )
        top = flagged.loc[flagged["gap"].abs().nlargest(8).index].sort_index()
        shown = pd.DataFrame(
            {
                "Date": top.index.date,
                f"{future} %": top["future"].map("{:+.2f}".format),
                f"{etf} %": top["etf"].map("{:+.2f}".format),
                "Gap": top["gap"].map("{:+.2f}".format),
                "Roll window": top["in_window"].map({True: "yes", False: "no"}),
            }
        )
        details.append(f"### {future} vs {etf}\n\n{table(shown)}")

    sections = [
        "# Data-quality report",
        f"Raw data through {nyse[-1].date()}. Written by `src/quality.py`; "
        "run it again instead of editing this file.",
        "## Basic checks",
        f"- Duplicate rows: {duplicates}\n- Zero or negative prices: {bad_prices}",
        "## Prices (Yahoo Finance)",
        "Missing and extra days are measured against the days SPY traded, from each "
        "series' own start date. Moves are daily changes in the adjusted close.",
        table(coverage(prices, returns, nyse, "%")),
        "## Volatility (Yahoo Finance)",
        "Moves are in VIX points.",
        table(coverage(vix, vix_moves, nyse, "")),
        "## Yields and credit spreads (FRED)",
        "Moves are in basis points, from the previous available value.",
        table(coverage(rates, rate_moves, nyse, "bp")),
        "## Futures against matching ETFs",
        "Gap = futures return minus beta x ETF return, in percentage points. A day is "
        f"flagged when the gap exceeds {GAP_LIMIT} robust standard deviations. Roll "
        "windows are days 15-24 (equity) and 19-23 (Treasury) of March, June, "
        "September and December, chosen from where the gaps cluster in this data.",
        table(pd.DataFrame(summary)),
        "The eight largest gaps for each pair:",
        *details,
    ]
    REPORT.write_text("\n\n".join(sections) + "\n", encoding="utf-8", newline="\n")
    print(f"saved {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
