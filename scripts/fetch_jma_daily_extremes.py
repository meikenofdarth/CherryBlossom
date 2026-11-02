"""Fetch JMA daily mean/max/min temperature for the 18 multivariable sites.

This repeats JMA monthly page requests because the existing downloaded table
retained daily mean temperature only. It writes a separate output and resumes
successful station-month requests from a manifest.

Defaults request Nov--May, 1953--2024. Set JMA_START_YEAR, JMA_END_YEAR,
JMA_MONTHS, JMA_SITES, JMA_REQUEST_INTERVAL, or JMA_EXTREMES_OUTPUT to adjust.
"""

import os
import time
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
STATION_FILE = ROOT / "data/jma_daily_station_ids.csv"
OM_FILE = ROOT / "data/openmeteo_multivar_nov_may.csv"
OUTPUT = ROOT / os.environ.get("JMA_EXTREMES_OUTPUT", "data/jma_daily_extremes.csv")
MANIFEST = OUTPUT.with_name(OUTPUT.stem + "_completed.csv")
FAILURES = OUTPUT.with_name(OUTPUT.stem + "_failures.csv")
REQUEST_INTERVAL = float(os.environ.get("JMA_REQUEST_INTERVAL", "1.0"))


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_row = self.in_cell = False
        self.rows, self.row, self.text = [], [], ""

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.in_row, self.row = True, []
        elif self.in_row and tag in ("td", "th"):
            self.in_cell, self.text = True, ""

    def handle_data(self, data):
        if self.in_cell:
            self.text += data

    def handle_endtag(self, tag):
        if self.in_row and tag in ("td", "th"):
            self.row.append(" ".join(self.text.split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append(self.row)
            self.in_row = False


def number(value):
    try:
        return float(value.replace(",", ""))
    except (AttributeError, ValueError):
        return float("nan")


def parse_month(html, station, year, month):
    parser = TableParser()
    parser.feed(html)
    records = []
    for row in parser.rows:
        if not row or not row[0].isdigit() or len(row) < 9:
            continue
        try:
            day = int(row[0])
            date = pd.Timestamp(year=year, month=month, day=day)
        except (ValueError, TypeError):
            continue
        # The JMA daily table fields parsed by the existing project fetcher
        # place mean, maximum, and minimum temperature in columns 6, 7, and 8.
        records.append({
            "Site Name": station["Site Name"],
            "Date": date.strftime("%Y-%m-%d"),
            "Temp_Mean_JMA": number(row[6]),
            "Temp_Max_JMA": number(row[7]),
            "Temp_Min_JMA": number(row[8]),
            "Prec_No": station["Prec_No"],
            "Block_No": station["Block_No"],
        })
    return pd.DataFrame(records)


def completed_keys():
    if not MANIFEST.exists():
        return set()
    df = pd.read_csv(MANIFEST)
    return set(map(tuple, df[["Site Name", "Year", "Month"]].itertuples(index=False, name=None)))


def append_frame(frame, path):
    if frame.empty:
        return
    frame.to_csv(path, mode="a", header=not path.exists(), index=False)


def main():
    start_year = int(os.environ.get("JMA_START_YEAR", "1953"))
    end_year = int(os.environ.get("JMA_END_YEAR", "2024"))
    months = [int(x) for x in os.environ.get("JMA_MONTHS", "11,12,1,2,3,4,5").split(",")]
    requested = {x.strip() for x in os.environ.get("JMA_SITES", "").split(",") if x.strip()}
    stations = pd.read_csv(STATION_FILE).to_dict("records")
    om_sites = set(pd.read_csv(OM_FILE, usecols=["Site Name"])["Site Name"].unique())
    stations = [s for s in stations if s["Site Name"] in om_sites]
    if requested:
        stations = [s for s in stations if s["Site Name"] in requested]

    done = completed_keys()
    total = len(stations) * (end_year - start_year + 1) * len(months)
    todo = sum((s["Site Name"], y, m) not in done
               for s in stations for y in range(start_year, end_year + 1) for m in months)
    print(f"Stations: {len(stations)}; station-month requests remaining: {todo}/{total}")
    print(f"Output: {OUTPUT}; successful-month manifest: {MANIFEST}")

    session = requests.Session()
    session.headers.update({"User-Agent": "SakuraBloomResearch/1.0"})
    failures = []
    for station in stations:
        for year in range(start_year, end_year + 1):
            for month in months:
                key = (station["Site Name"], year, month)
                if key in done:
                    continue
                try:
                    response = session.get(
                        "https://www.data.jma.go.jp/stats/etrn/view/daily_s1.php",
                        params={"prec_no": station["Prec_No"],
                                "block_no": station["Block_No"],
                                "year": year, "month": month,
                                "day": "", "view": "p1"},
                        timeout=30,
                    )
                    response.raise_for_status()
                    if "ページを表示することが出来ませんでした" in response.text:
                        raise RuntimeError("JMA returned an error page")
                    records = parse_month(response.text, station, year, month)
                    append_frame(records, OUTPUT)
                    manifest_row = pd.DataFrame([{
                        "Site Name": station["Site Name"], "Year": year,
                        "Month": month, "Rows": len(records),
                    }])
                    append_frame(manifest_row, MANIFEST)
                    done.add(key)
                    print(f"{station['Site Name']} {year}-{month:02d}: "
                          f"{len(records)} daily rows", flush=True)
                except Exception as exc:
                    failures.append({"Site Name": station["Site Name"],
                                     "Year": year, "Month": month,
                                     "Error": str(exc)})
                    print(f"FAILED {station['Site Name']} {year}-{month:02d}: {exc}", flush=True)
                time.sleep(REQUEST_INTERVAL)
    if failures:
        pd.DataFrame(failures).to_csv(FAILURES, index=False)
        print(f"Failures: {len(failures)}; see {FAILURES}")
    else:
        pd.DataFrame(columns=["Site Name", "Year", "Month", "Error"]).to_csv(FAILURES, index=False)
        print("Failures: 0")


if __name__ == "__main__":
    main()
