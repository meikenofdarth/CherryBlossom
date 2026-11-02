"""Fetch multi-variable daily weather from Open-Meteo for the 20 JMA sites.

Run manually — this makes 20 archive API requests:
    python3 scripts/fetch_openmeteo_multivar.py

Variables fetched:
    temperature_2m_mean, temperature_2m_max, temperature_2m_min,
    relative_humidity_2m_mean, pressure_msl_mean, precipitation_sum,
    sunshine_duration, wind_speed_10m_max

Requests are one station at a time.  Successful sites are saved after each
response, so rerunning skips completed sites and retries only missing ones.
"""

from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
import time

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
COORDINATES = ROOT / "data/JMA-kaggle_dataest/station_coords_template.csv"
JMA_STATIONS = ROOT / "data/jma_daily_station_ids.csv"
OUTPUT = ROOT / "data/openmeteo_multivar_nov_may.csv"
FAILURES = ROOT / "data/openmeteo_multivar_failures.csv"
START_DATE = "1953-01-01"
END_DATE = "2024-12-31"
TARGET_MONTHS = {1, 2, 3, 4, 5, 11, 12}
REQUEST_INTERVAL = 10          # seconds between stations
MAX_RETRIES = 5
URL = "https://archive-api.open-meteo.com/v1/archive"

DAILY_VARS = ",".join([
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "relative_humidity_2m_mean",
    "pressure_msl_mean",
    "precipitation_sum",
    "sunshine_duration",
    "wind_speed_10m_max",
])

# Friendly column names for the output CSV
RENAME = {
    "temperature_2m_mean": "Temp_Mean",
    "temperature_2m_max": "Temp_Max",
    "temperature_2m_min": "Temp_Min",
    "relative_humidity_2m_mean": "Humidity_Mean",
    "pressure_msl_mean": "Pressure_MSL",
    "precipitation_sum": "Precip_mm",
    "sunshine_duration": "Sunshine_s",     # seconds; we convert to hours below
    "wind_speed_10m_max": "Wind_Max_ms",
}


def main() -> None:
    stations = pd.read_csv(JMA_STATIONS)[["Site Name"]]
    coordinates = pd.read_csv(COORDINATES)
    coords = coordinates.set_index("Site Name")[["Latitude", "Longitude"]]
    stations = stations.join(coords, on="Site Name")
    if stations[["Latitude", "Longitude"]].isna().any().any():
        missing = stations.loc[stations["Latitude"].isna(), "Site Name"].tolist()
        raise ValueError(f"Missing coordinates for: {missing}")

    # ---- resume support --------------------------------------------------
    completed = set()
    if OUTPUT.exists():
        prior = pd.read_csv(OUTPUT, usecols=["Site Name", "Date"])
        prior["Date"] = pd.to_datetime(prior["Date"], format="mixed", errors="coerce")
        for site, rows in prior.groupby("Site Name"):
            if (len(rows) >= 15_000
                    and rows["Date"].min() <= pd.Timestamp("1953-01-07")
                    and rows["Date"].max() >= pd.Timestamp("2024-12-24")):
                completed.add(site)

    session = requests.Session()
    session.headers.update({"User-Agent": "SakuraBloomResearch/1.0"})
    failures: dict[str, str] = {}
    if FAILURES.exists():
        failures = pd.read_csv(FAILURES).set_index("Site Name")["Error"].to_dict()

    def save_failures() -> None:
        pd.DataFrame(
            [{"Site Name": s, "Error": e} for s, e in failures.items()],
            columns=["Site Name", "Error"],
        ).to_csv(FAILURES, index=False)

    for row in stations.itertuples(index=False):
        site_name = row[0]
        lat, lon = row[1], row[2]
        if site_name in completed:
            print(f"{site_name}: already downloaded; skipping", flush=True)
            continue

        response = None
        error = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = session.get(URL, params={
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": START_DATE,
                    "end_date": END_DATE,
                    "daily": DAILY_VARS,
                    "timezone": "Asia/Tokyo",
                }, timeout=180)
                response.raise_for_status()
                payload = response.json()
                if "daily" not in payload:
                    raise RuntimeError(
                        payload.get("reason", "No daily data in response"))
                break
            except Exception as exc:
                error = str(exc)
                status = getattr(
                    getattr(exc, "response", None), "status_code", None)
                if status == 429:
                    retry_after = getattr(
                        exc.response, "headers", {}).get("Retry-After")
                    try:
                        wait_seconds = float(retry_after)
                    except (TypeError, ValueError):
                        try:
                            wait_seconds = max(0, (
                                parsedate_to_datetime(retry_after) -
                                pd.Timestamp.now(tz="UTC").to_pydatetime()
                            ).total_seconds())
                        except (TypeError, ValueError, OverflowError):
                            wait_seconds = min(60 * 2 ** (attempt - 1), 900)
                else:
                    wait_seconds = min(2 ** attempt, 60)
                failures[site_name] = error
                save_failures()
                response = None
                if attempt < MAX_RETRIES:
                    print(f"{site_name}: request failed (attempt {attempt}/"
                          f"{MAX_RETRIES}); retrying in {wait_seconds:.0f}s",
                          flush=True)
                    time.sleep(wait_seconds)

        if response is None:
            failures[site_name] = error
            save_failures()
            print(f"FAILED {site_name}: {error}", flush=True)
            continue

        # ---- parse response -----------------------------------------------
        daily = payload["daily"]
        elevation = payload.get("elevation", None)
        result = pd.DataFrame({"Date": pd.to_datetime(daily["time"])})
        for api_name, col_name in RENAME.items():
            result[col_name] = daily.get(api_name)

        # Convert sunshine from seconds to hours
        if "Sunshine_s" in result.columns:
            result["Sunshine_h"] = result["Sunshine_s"] / 3600.0
            result.drop(columns=["Sunshine_s"], inplace=True)

        result.insert(0, "Site Name", site_name)
        result["Latitude"] = lat
        result["Longitude"] = lon
        result["Elevation_m"] = elevation
        result["Source"] = "Open-Meteo archive API"
        result["Retrieval_Date"] = date.today().isoformat()

        # Filter to Nov–May only and drop rows where all weather cols are NaN
        weather_cols = [c for c in result.columns
                        if c.startswith(("Temp", "Humid", "Pressure",
                                         "Precip", "Sunshine", "Wind"))]
        result = result[result["Date"].dt.month.isin(TARGET_MONTHS)]
        result = result.dropna(subset=weather_cols, how="all")
        result["Date"] = result["Date"].dt.strftime("%Y-%m-%d")

        # Merge with any previously saved data (replace this station)
        if OUTPUT.exists():
            old = pd.read_csv(OUTPUT)
            old = old[old["Site Name"] != site_name]
            result = pd.concat([old, result], ignore_index=True)
        result.sort_values(["Site Name", "Date"]).to_csv(OUTPUT, index=False)
        n_rows = len(result[result["Site Name"] == site_name])
        failures.pop(site_name, None)
        save_failures()
        print(f"{site_name}: saved {n_rows:,} seasonal days "
              f"(elev={elevation}m)", flush=True)
        time.sleep(REQUEST_INTERVAL)

    save_failures()
    if failures:
        print(f"\n{len(failures)} station(s) failed; rerun to retry.")
    else:
        print(f"\nAll stations saved to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
