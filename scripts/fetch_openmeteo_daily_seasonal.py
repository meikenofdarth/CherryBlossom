"""Fetch November--May Open-Meteo daily temperatures for the 20 JMA sites.

Run manually because this makes 20 large archive requests:
    python3 scripts/fetch_openmeteo_daily_seasonal.py

Requests are made one station at a time. Successful sites are saved after each
response, so rerunning skips completed sites and retries only missing ones.
"""

from datetime import date
from pathlib import Path
import time
from email.utils import parsedate_to_datetime

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
COORDINATES = ROOT / "data/JMA-kaggle_dataest/station_coords_template.csv"
JMA_STATIONS = ROOT / "data/jma_daily_station_ids.csv"
OUTPUT = ROOT / "data/openmeteo_daily_nov_may.csv"
FAILURES = ROOT / "data/openmeteo_daily_nov_may_failures.csv"
START_DATE = "1953-01-01"
END_DATE = "2024-12-31"
TARGET_MONTHS = {1, 2, 3, 4, 5, 11, 12}
REQUEST_INTERVAL = 10
URL = "https://archive-api.open-meteo.com/v1/archive"


def main() -> None:
    stations = pd.read_csv(JMA_STATIONS)[["Site Name"]]
    coordinates = pd.read_csv(COORDINATES)
    coords = coordinates.set_index("Site Name")[["Latitude", "Longitude"]]
    stations = stations.join(coords, on="Site Name")
    if stations[["Latitude", "Longitude"]].isna().any().any():
        missing = stations.loc[stations["Latitude"].isna(), "Site Name"].tolist()
        raise ValueError(f"Missing coordinates for: {missing}")

    completed = set()
    if OUTPUT.exists():
        prior = pd.read_csv(OUTPUT, usecols=["Site Name", "Date"])
        prior["Date"] = pd.to_datetime(prior["Date"], format="mixed", errors="coerce")
        # A site is complete only if it has broad coverage across the requested
        # season; partial data can be retried safely and replaced below.
        for site, rows in prior.groupby("Site Name"):
            if (len(rows) >= 15_000 and
                    rows["Date"].min() <= pd.Timestamp("1953-01-07") and
                    rows["Date"].max() >= pd.Timestamp("2024-12-24")):
                completed.add(site)

    session = requests.Session()
    session.headers.update({"User-Agent": "SakuraBloomResearch/1.0"})
    failures = {}
    if FAILURES.exists():
        failures = (pd.read_csv(FAILURES).set_index("Site Name")["Error"].to_dict())

    def save_failures() -> None:
        pd.DataFrame(
            [{"Site Name": site, "Error": error} for site, error in failures.items()],
            columns=["Site Name", "Error"],
        ).to_csv(FAILURES, index=False)

    for row in stations.itertuples(index=False):
        if row[0] in completed:
            print(f"{row[0]}: already downloaded; skipping", flush=True)
            continue

        response = None
        error = None
        for attempt in range(1, 6):
            try:
                response = session.get(URL, params={
                    "latitude": row[1],
                    "longitude": row[2],
                    "start_date": START_DATE,
                    "end_date": END_DATE,
                    "daily": "temperature_2m_mean",
                    "timezone": "Asia/Tokyo",
                }, timeout=180)
                response.raise_for_status()
                payload = response.json()
                if "daily" not in payload:
                    raise RuntimeError(payload.get("reason", "No daily data in response"))
                break
            except Exception as exc:
                error = str(exc)
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status == 429:
                    retry_after = getattr(exc.response, "headers", {}).get("Retry-After")
                    try:
                        wait_seconds = float(retry_after)
                    except (TypeError, ValueError):
                        try:
                            wait_seconds = max(0, (parsedate_to_datetime(retry_after) -
                                                   pd.Timestamp.now(tz="UTC").to_pydatetime()).total_seconds())
                        except (TypeError, ValueError, OverflowError):
                            wait_seconds = min(60 * 2 ** (attempt - 1), 900)
                else:
                    wait_seconds = min(2 ** attempt, 60)
                failures[row[0]] = error
                save_failures()
                response = None
                if attempt < 5:
                    print(f"{row[0]}: request failed (attempt {attempt}/5); retrying in {wait_seconds:.0f}s", flush=True)
                    time.sleep(wait_seconds)

        if response is None:
            failures[row[0]] = error
            save_failures()
            print(f"FAILED {row[0]}: {error}", flush=True)
            continue

        daily = payload["daily"]
        result = pd.DataFrame({
            "Site Name": row[0],
            "Date": pd.to_datetime(daily["time"]),
            "Temp": daily["temperature_2m_mean"],
            "Latitude": row[1],
            "Longitude": row[2],
            "Source": "Open-Meteo archive API",
            "Variable": "temperature_2m_mean",
            "Units": payload.get("daily_units", {}).get("temperature_2m_mean", "unknown"),
            "Timezone": payload.get("timezone", "Asia/Tokyo"),
            "Retrieval Date": date.today().isoformat(),
        })
        result = result[result["Date"].dt.month.isin(TARGET_MONTHS)].dropna(subset=["Temp"])
        result["Date"] = result["Date"].dt.strftime("%Y-%m-%d")

        if OUTPUT.exists():
            old = pd.read_csv(OUTPUT)
            old = old[old["Site Name"] != row[0]]
            result = pd.concat([old, result], ignore_index=True)
        result.sort_values(["Site Name", "Date"]).to_csv(OUTPUT, index=False)
        failures.pop(row[0], None)
        save_failures()
        print(f"{row[0]}: saved {len(result[result['Site Name'] == row[0]]):,} seasonal days", flush=True)
        time.sleep(REQUEST_INTERVAL)

    save_failures()
    if failures:
        print(f"{len(failures)} station requests failed; rerun to retry them.")
    else:
        print(f"All available station requests saved to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
