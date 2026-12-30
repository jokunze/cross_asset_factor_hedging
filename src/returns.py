"""Turn clean prices and rates into daily returns and changes.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\returns.py

Files written to data/processed/:
    returns.parquet     one column per series, not standardized:
                          ETFs, futures, CDX proxies   log return (0.01 = 1%)
                          dDGS*, dBAML*                change in basis points
                          dVIX                         change in points
    cdx_beta.csv        IEF hedge ratio used in the main CDX proxy, by day

Standardizing is left to the factor step, where it is done inside each window.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

DAYS_PER_YEAR = 252
EQUITY = "SPY"  # held constant when estimating the credit ETF's rate exposure
# Assumption: HYG has roughly half the interest-rate sensitivity of IEF
FIXED_RATIO = 0.5


def rate_beta(credit, rates, equity, window):
    """Beta of credit to rates with equity held constant, from past days only.

    This is the rates coefficient in: credit = a + b1 x rates + b2 x equity.
    A regression on rates alone gives a misleading, often negative beta, because
    high yield also moves with equities, which often move against Treasuries.
    """

    def cov(a, b):
        return a.rolling(window).cov(b)

    numerator = cov(credit, rates) * cov(equity, equity) - cov(
        credit, equity
    ) * cov(rates, equity)
    denominator = (
        cov(rates, rates) * cov(equity, equity) - cov(rates, equity) ** 2
    )
    return (numerator / denominator).shift(1)  # use yesterday's estimate today


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    prices = pd.read_parquet(DATA / "prices.parquet")
    rates = pd.read_parquet(DATA / "rates.parquet")

    vix_change = prices.pop("^VIX").diff().rename("dVIX")
    rate_changes = (rates.diff() * 100).add_prefix("d")

    # Positions add up in simple returns, so build the proxies there, then take logs
    simple = prices.pct_change(fill_method=None)
    long, short = simple[cfg["cdx_proxy"]["long"]], simple[cfg["cdx_proxy"]["short"]]
    window = cfg["model"]["window_years"] * DAYS_PER_YEAR
    beta = rate_beta(long, short, simple[EQUITY], window)
    simple["CDX_PROXY"] = long - beta * short
    simple["CDX_PROXY_FIXED"] = long - FIXED_RATIO * short

    returns = pd.concat([np.log1p(simple), rate_changes, vix_change], axis=1)
    returns = returns.iloc[1:]  # the first day has no previous price

    returns.to_parquet(DATA / "returns.parquet")
    beta.dropna().rename("beta").to_csv(DATA / "cdx_beta.csv", float_format="%.6f")
    print(f"saved {returns.shape[0]} days x {returns.shape[1]} series")
    print(f"CDX_PROXY starts {beta.first_valid_index().date()}")


if __name__ == "__main__":
    main()
