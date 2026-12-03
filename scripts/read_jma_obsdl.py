"""Read CSVs downloaded by hand from JMA's bulk download page (obsdl) into one table.

Download settings (see docs/jma_bulk_download_steps.md): daily values, item
"daily mean temperature" (日平均気温), period "specific period over several years"
1 Nov - 31 May, 1952 to 2023, default display options (values stored as numbers,
with quality and homogeneity columns). Stations: one batch per file, from
data/jma_obsdl_batches.csv.

Usage:
    python3 scripts/read_jma_obsdl.py data/raw/jma_obsdl/*.csv

Writes data/jma_daily_full_network_obsdl.csv with the columns of the earlier
scraped file (Site Name, Date, Temp, Year, Month, Source, Prec_No, Block_No) plus
Quality (JMA quality code: 8 normal, 5 quasi-normal, 4 insufficient, 2 doubtful,
1 missing) and Homogeneity (JMA homogeneity number; it changes when the station
moves or its instruments change, and is numbered afresh in each file).

Temp is kept only where Quality is 8, matching the scraped JMA pages, where any
value with a ")" or "]" mark failed to parse and was dropped. Rows with other
quality codes keep Temp empty, so coverage rules can see them.

Checks printed: stations found per file, stations missing, seasons per station,
and agreement with any overlapping days in data/jma_daily_full_network.csv
(the partial page-by-page fetch).
"""

import csv
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
IDS = DATA / "jma_obsdl_batches.csv"
SCRAPED = DATA / "jma_daily_full_network.csv"
OUTPUT = DATA / "jma_daily_full_network_obsdl.csv"
DATE_RE = re.compile(r"^\d{4}/\d{1,2}/\d{1,2}$")


def read_rows(path):
    raw = Path(path).read_bytes()
    for enc in ("cp932", "utf-8-sig"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"{path}: not Shift_JIS or UTF-8")
    return list(csv.reader(text.splitlines()))


def row_date(row):
    """Date of a data row: 'yyyy/m/d' in the first cell, or year, month, day in the first three."""
    if row and DATE_RE.match(row[0].strip()):
        return pd.Timestamp(row[0].strip().replace("/", "-")), 1
    if len(row) >= 3 and all(c.strip().isdigit() for c in row[:3]):
        y, m, d = (int(c) for c in row[:3])
        return pd.Timestamp(year=y, month=m, day=d), 3
    return None, 0


def parse_file(path, names):
    rows = read_rows(path)
    first = next((i for i, r in enumerate(rows) if row_date(r)[0] is not None), None)
    if first is None:
        raise ValueError(f"{path}: no data rows found (expected dates like 1952/11/1)")
    header = [r for r in rows[:first] if any(c.strip() for c in r)]
    station_row = next((r for r in header if sum(c.strip() in names for c in r) > 0), None)
    if station_row is None:
        raise ValueError(f"{path}: no header row with a known station name")
    label_row = header[-1]
    _, ncol_date = row_date(rows[first])
    # Each station block: value column (empty label), then 品質情報, then 均質番号.
    blocks = {}
    for c in range(ncol_date, len(station_row)):
        st = station_row[c].strip()
        if st not in names:
            continue
        lab = label_row[c].strip() if c < len(label_row) else ""
        b = blocks.setdefault(st, {})
        if "品質" in lab:
            b["q"] = c
        elif "均質" in lab:
            b["h"] = c
        elif "現象なし" in lab:
            continue
        elif "v" not in b:
            b["v"] = c
    bad = [st for st, b in blocks.items() if not {"v", "q", "h"} <= set(b)]
    if bad:
        raise ValueError(f"{path}: could not find value/quality/homogeneity columns for {bad}")
    out = []
    for r in rows[first:]:
        date, _ = row_date(r)
        if date is None:
            continue
        for st, b in blocks.items():
            val, q, h = (r[b[k]].strip() if b[k] < len(r) else "" for k in ("v", "q", "h"))
            out.append({"Japanese Name": st, "Date": date, "Value": val, "Quality": q, "Homogeneity": h})
    df = pd.DataFrame(out)
    df["File"] = Path(path).name
    return df


def main(paths):
    if not paths:
        sys.exit(__doc__)
    ids = pd.read_csv(IDS)
    names = set(ids["Japanese Name"])
    parts = []
    for p in paths:
        d = parse_file(p, names)
        found = sorted(d["Japanese Name"].unique())
        print(f"{Path(p).name}: {len(found)} stations, {d.Date.min():%Y-%m-%d} to {d.Date.max():%Y-%m-%d}")
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    dup = d.duplicated(["Japanese Name", "Date"], keep=False)
    if dup.any():
        same = d[dup].groupby(["Japanese Name", "Date"]).Value.nunique().max() == 1
        print(f"note: {dup.sum()} duplicate station-days across files ({'identical' if same else 'CONFLICTING'}); keeping first")
        d = d.drop_duplicates(["Japanese Name", "Date"])
    d = d.merge(ids[["Japanese Name", "Site Name", "Prec_No", "Block_No"]], on="Japanese Name")
    d["Quality"] = pd.to_numeric(d.Quality, errors="coerce").astype("Int64")
    d["Homogeneity"] = pd.to_numeric(d.Homogeneity, errors="coerce").astype("Int64")
    v = pd.to_numeric(d.Value, errors="coerce")
    d["Temp"] = v.where(d.Quality == 8)
    d["Year"], d["Month"] = d.Date.dt.year, d.Date.dt.month
    d = d[d.Month.isin([11, 12, 1, 2, 3, 4, 5])]
    d["Source"] = "JMA obsdl daily"
    cols = ["Site Name", "Date", "Temp", "Year", "Month", "Source", "Prec_No", "Block_No", "Quality", "Homogeneity", "File"]
    d = d[cols].sort_values(["Site Name", "Date"])
    d.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d")

    missing = sorted(set(ids["Site Name"]) - set(d["Site Name"]))
    print(f"\nwrote {OUTPUT.relative_to(ROOT)}: {d['Site Name'].nunique()} stations, {len(d)} station-days")
    print("missing stations:", ", ".join(missing) if missing else "none")
    q = d.Quality.value_counts().sort_index()
    print("quality codes (8 normal, 5 quasi-normal, 4 insufficient, 2 doubtful, 1 missing):", {int(k): int(v) for k, v in q.items()})
    season = d.Year + (d.Month >= 11)
    n = d.assign(season=season).dropna(subset=["Temp"]).groupby("Site Name").season.nunique()
    print(f"seasons with data per station: min {n.min()}, median {int(n.median())}, max {n.max()}")
    moved = d.groupby("Site Name").Homogeneity.nunique()
    print(f"stations with a homogeneity break in the window: {(moved > 1).sum()}")

    if SCRAPED.exists():
        s = pd.read_csv(SCRAPED, usecols=["Site Name", "Date", "Temp"], parse_dates=["Date"])
        m = s.merge(d[["Site Name", "Date", "Temp"]], on=["Site Name", "Date"], suffixes=("_page", "_obsdl")).dropna()
        if len(m):
            diff = (m.Temp_page - m.Temp_obsdl).abs()
            print(f"check vs page-by-page fetch: {len(m)} overlapping days, {int((diff > 0.05).sum())} differ (max {diff.max():.1f} °C)")


if __name__ == "__main__":
    main(sys.argv[1:])
