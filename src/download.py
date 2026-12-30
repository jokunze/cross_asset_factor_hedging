"""Download the raw data into data/raw/ without changing any values.

Usage, from the project folder:
    .venv\\Scripts\\python.exe src\\download.py             # only what is missing
    .venv\\Scripts\\python.exe src\\download.py --refresh   # download everything again

Files written:
    yahoo.parquet        date, ticker, close, adj_close, volume
    fred.parquet         date, series, value (in percent)
    french_*.zip         Ken French files exactly as published
"""

import argparse
import io
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests
import yaml
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRENCH_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FRENCH_FILES = {
    "french_5factors_daily.zip": "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip",
    "french_momentum_daily.zip": "F-F_Momentum_Factor_daily_CSV.zip",
}


def get(url, params=None, tries=3):
    """Fetch a URL, retrying because free servers sometimes time out."""
    for attempt in range(1, tries + 1):
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            if attempt == tries:
                raise
            time.sleep(2 * attempt)


def fetch_yahoo(cfg):
    tickers = [t for group in cfg["tickers"].values() for t in group]
    # Yahoo's end date is exclusive. Stopping at today's New York date leaves out
    # today's bar, which is incomplete while the market is open.
    end = cfg["dates"]["end"] or str(pd.Timestamp.now(tz="America/New_York").date())
    wide = yf.download(
        tickers,
        start=cfg["dates"]["start"],
        end=end,
        auto_adjust=False,  # keep both the raw and the dividend-adjusted close
        threads=False,  # parallel downloads can lock the yfinance cache file
        progress=False,
    )
    parts = []
    for ticker in tickers:
        part = pd.DataFrame(
            {
                "close": wide[("Close", ticker)],
                "adj_close": wide[("Adj Close", ticker)],
                "volume": wide[("Volume", ticker)],
            }
        ).dropna(subset=["close"])
        # Yahoo can still send today's unfinished bar for futures
        part = part[part.index < pd.Timestamp(end)]
        if part.empty:
            raise RuntimeError(f"Yahoo returned no data for {ticker}")
        part.insert(0, "ticker", ticker)
        parts.append(part)
    return pd.concat(parts).rename_axis("date").reset_index()


def fetch_fred(cfg):
    parts = []
    for series in [s for group in cfg["fred"].values() for s in group]:
        params = {"id": series, "cosd": cfg["dates"]["start"]}
        if cfg["dates"]["end"]:
            params["coed"] = cfg["dates"]["end"]
        part = pd.read_csv(io.BytesIO(get(FRED_URL, params)), na_values=".")
        if part.shape[1] != 2 or part.iloc[:, 1].notna().sum() == 0:
            raise RuntimeError(f"FRED returned no data for {series}")
        part.columns = ["date", "value"]
        part["date"] = pd.to_datetime(part["date"])
        part.insert(1, "series", series)
        parts.append(part)  # empty days are kept: they are holidays in the source
    return pd.concat(parts, ignore_index=True)


def save(path, write):
    """Write to a temporary file first, so a failure never leaves half a file."""
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    tmp.replace(path)
    print(f"saved    {path.name} ({path.stat().st_size / 1024:,.0f} KB)")


def main():
    parser = argparse.ArgumentParser(description="Download the raw data.")
    parser.add_argument(
        "--refresh", action="store_true", help="download again and overwrite"
    )
    refresh = parser.parse_args().refresh

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    RAW.mkdir(parents=True, exist_ok=True)

    def needed(path):
        if path.exists() and not refresh:
            print(f"skipped  {path.name} (already there)")
            return False
        return True

    for name, fetch in {
        "yahoo.parquet": fetch_yahoo,
        "fred.parquet": fetch_fred,
    }.items():
        path = RAW / name
        if needed(path):
            data = fetch(cfg)
            save(path, lambda tmp: data.to_parquet(tmp, index=False))

    for name, remote in FRENCH_FILES.items():
        path = RAW / name
        if needed(path):
            content = get(FRENCH_URL + remote)
            if not zipfile.is_zipfile(io.BytesIO(content)):
                raise RuntimeError(f"Ken French: {remote} is not a zip file")
            save(path, lambda tmp: tmp.write_bytes(content))


if __name__ == "__main__":
    main()
