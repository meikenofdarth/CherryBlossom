"""Fetch JMA daily mean temperature (Nov-May) for every Somei-yoshino station.

For the full-network chill-threshold study (docs/chill_threshold_study_plan.md).
Stations: those with >= 20 seasons whose assigned first-bloom taxon is
Somei-yoshino in data/station_year_species_audit.csv, minus the stations already
in data/jma_daily_nov_may_available.csv.

Step 1 (about 60 small requests): find each station's prefecture code (prec_no)
by reading JMA's prefecture pages and matching the block number 47xxx.
Writes data/jma_daily_station_ids_full.csv.

Step 2 (about 33,000 requests, one per station-month, 1 s apart; roughly 10 h):
fetch daily mean temperature for Nov 1952 - May 2024. Rows are appended to
data/jma_daily_full_network.csv as they arrive, so the script can be stopped
with Ctrl-C and restarted: finished station-months are skipped.

Usage:
    python3 scripts/fetch_jma_daily_full_network.py --resolve-only
    python3 scripts/fetch_jma_daily_full_network.py
    python3 scripts/fetch_jma_daily_full_network.py --sites Tokyo,Sendai
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_jma_daily_streaming import parse_month  # noqa: E402

DATA = ROOT / "data"
AUDIT = DATA / "station_year_species_audit.csv"
EXISTING = DATA / "jma_daily_nov_may_available.csv"
IDS = DATA / "jma_daily_station_ids_full.csv"
OUTPUT = DATA / "jma_daily_full_network.csv"
FAILURES = DATA / "jma_daily_full_network_failures.csv"

PREC_CODES = list(range(11, 25)) + [31, 32, 33, 34, 35, 36, 40, 41, 42, 43, 44, 45, 46, 48, 49, 50,
                                    51, 52, 53, 54, 55, 56, 57, 60, 61, 62, 63, 64, 65, 66, 67, 68,
                                    69, 71, 72, 73, 74, 81, 82, 83, 84, 85, 86, 87, 88, 91]
MONTHS = (11, 12, 1, 2, 3, 4, 5)
FIRST_SEASON, LAST_SEASON = 1953, 2024
MIN_SEASONS = 20
REQUEST_INTERVAL = 1.0
USER_AGENT = "SakuraBloomResearch/1.0"


def target_stations():
    a = pd.read_csv(AUDIT)
    s = a[a.First_Bloom_Assigned_Target_Taxon == "Somei-yoshino"]
    s = (s.groupby(["Site Name", "JMA_Station_Number", "JMA_Japanese_Name"]).size()
         .reset_index(name="n"))
    s = s[s.n >= MIN_SEASONS]
    have = set(pd.read_csv(EXISTING, usecols=["Site Name"])["Site Name"].unique())
    s = s[~s["Site Name"].isin(have)].copy()
    s["Block_No"] = 47000 + s.JMA_Station_Number.astype(int)
    return s


def resolve(session, stations):
    """Map block_no -> prec_no from JMA prefecture pages; stop once all are found."""
    wanted = set(stations.Block_No)
    found = {}
    pattern = re.compile(r"prec_no=(\d+)&(?:amp;)?block_no=(47\d{3})")
    for prec in PREC_CODES:
        if wanted <= set(found):
            break
        r = session.get("https://www.data.jma.go.jp/stats/etrn/select/prefecture.php",
                        params={"prec_no": prec, "block_no": "", "year": "", "month": "",
                                "day": "", "view": ""}, timeout=30)
        r.raise_for_status()
        for p, b in pattern.findall(r.text):
            b = int(b)
            if b in wanted and int(p) == prec:
                found.setdefault(b, prec)
        print(f"prec_no {prec}: {len(found)}/{len(wanted)} stations found", flush=True)
        time.sleep(REQUEST_INTERVAL)
    out = stations.assign(Prec_No=stations.Block_No.map(found))
    missing = out[out.Prec_No.isna()]
    if len(missing):
        print("Not found:", ", ".join(missing["Site Name"]))
    out = out.dropna(subset=["Prec_No"]).astype({"Prec_No": int})
    out = out.rename(columns={"JMA_Japanese_Name": "Japanese Name"})
    out[["Site Name", "Japanese Name", "Prec_No", "Block_No"]].to_csv(IDS, index=False)
    print(f"wrote {IDS} ({len(out)} stations)")


def station_months():
    for season in range(FIRST_SEASON, LAST_SEASON + 1):
        for m in MONTHS:
            yield (season - 1 if m >= 11 else season), m


def fetch(session, sites):
    stations = pd.read_csv(IDS)
    if sites:
        stations = stations[stations["Site Name"].isin(sites)]
    done = set()
    if OUTPUT.exists():
        prev = pd.read_csv(OUTPUT, usecols=["Site Name", "Year", "Month"]).drop_duplicates()
        done = set(map(tuple, prev.itertuples(index=False, name=None)))
    todo = [(st, y, m) for st in stations.to_dict("records") for y, m in station_months()
            if (st["Site Name"], y, m) not in done]
    print(f"{len(todo)} station-months to fetch (~{len(todo) * 1.3 / 3600:.1f} h)", flush=True)
    failures = []
    for i, (st, y, m) in enumerate(todo, 1):
        try:
            r = session.get("https://www.data.jma.go.jp/stats/etrn/view/daily_s1.php",
                            params={"prec_no": st["Prec_No"], "block_no": st["Block_No"],
                                    "year": y, "month": m, "day": "", "view": "p1"}, timeout=30)
            r.raise_for_status()
            if "ページを表示することが出来ませんでした" in r.text:
                raise RuntimeError("JMA returned an error page")
            rows = parse_month(r.text, st, y, m)
            if rows.empty:
                raise RuntimeError("no parseable daily mean values")
            rows.to_csv(OUTPUT, mode="a", header=not OUTPUT.exists(), index=False)
            if i % 50 == 0 or i == len(todo):
                print(f"[{i}/{len(todo)}] {st['Site Name']} {y}-{m:02d}: {len(rows)} days", flush=True)
        except Exception as e:  # keep going; failures are listed at the end
            failures.append({"Site Name": st["Site Name"], "Year": y, "Month": m, "Error": str(e)})
            print(f"FAILED {st['Site Name']} {y}-{m:02d}: {e}", flush=True)
        time.sleep(REQUEST_INTERVAL)
    pd.DataFrame(failures, columns=["Site Name", "Year", "Month", "Error"]).to_csv(FAILURES, index=False)
    print(f"done; failures: {len(failures)} (see {FAILURES.name})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--resolve-only", action="store_true", help="only find station codes (step 1)")
    ap.add_argument("--sites", default="", help="comma-separated site names to fetch (default: all)")
    args = ap.parse_args()
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    if args.resolve_only or not IDS.exists():
        resolve(session, target_stations())
    if not args.resolve_only:
        fetch(session, [s.strip() for s in args.sites.split(",") if s.strip()])


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
