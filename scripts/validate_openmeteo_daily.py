"""Validate daily Open-Meteo archive temperatures against same-day JMA data."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
JMA = ROOT / "data/jma_daily_nov_may_available.csv"
OPEN_METEO = ROOT / "data/openmeteo_daily_nov_may.csv"
PAIRS = ROOT / "data/weather_source_daily_validation.csv"
SUMMARY = ROOT / "data/weather_source_daily_validation_summary.csv"


def score(group: pd.DataFrame) -> dict:
    difference = group["OpenMeteo_Temp"] - group["JMA_Temp"]
    return {
        "Paired Days": len(group),
        "Bias OpenMeteo_minus_JMA_C": difference.mean(),
        "MAE_C": difference.abs().mean(),
        "RMSE_C": np.sqrt(np.mean(difference ** 2)),
        "Correlation": group["OpenMeteo_Temp"].corr(group["JMA_Temp"]),
    }


def main() -> None:
    if not OPEN_METEO.exists():
        raise FileNotFoundError(f"Run scripts/fetch_openmeteo_daily_seasonal.py first: {OPEN_METEO}")

    jma = pd.read_csv(JMA, usecols=["Site Name", "Date", "Temp"])
    open_meteo = pd.read_csv(OPEN_METEO, usecols=["Site Name", "Date", "Temp"])
    jma["Date"] = pd.to_datetime(jma["Date"], format="mixed", errors="coerce")
    open_meteo["Date"] = pd.to_datetime(open_meteo["Date"], format="mixed", errors="coerce")
    jma = jma.dropna(subset=["Date", "Temp"])
    open_meteo = open_meteo.dropna(subset=["Date", "Temp"])
    jma = jma.rename(columns={"Temp": "JMA_Temp"})
    open_meteo = open_meteo.rename(columns={"Temp": "OpenMeteo_Temp"})
    paired = jma.merge(open_meteo, on=["Site Name", "Date"], how="inner", validate="one_to_one")
    if paired.empty:
        raise ValueError("No matched station-days; check site names and date parsing")
    paired["Month"] = paired["Date"].dt.month
    paired.to_csv(PAIRS, index=False)

    summaries = []
    for (site, month), group in paired.groupby(["Site Name", "Month"]):
        summaries.append({"Site Name": site, "Month": month, **score(group)})
    for site, group in paired.groupby("Site Name"):
        summaries.append({"Site Name": site, "Month": "ALL", **score(group)})
    summary = pd.DataFrame(summaries)
    summary.to_csv(SUMMARY, index=False)

    pooled = score(paired)
    station_scores = summary[summary["Month"] == "ALL"]
    print(f"Matched daily observations: {len(paired):,}")
    print(f"Stations: {paired['Site Name'].nunique()}")
    print(f"Date range: {paired['Date'].min().date()} to {paired['Date'].max().date()}")
    print("Pooled day-level scores:")
    for key, value in pooled.items():
        print(f"  {key}: {value:.3f}")
    print("Median station-level scores:")
    for key in ["Bias OpenMeteo_minus_JMA_C", "MAE_C", "RMSE_C", "Correlation"]:
        print(f"  {key}: {station_scores[key].median():.3f}")
    print(f"Saved matched pairs to {PAIRS.relative_to(ROOT)}")
    print(f"Saved summaries to {SUMMARY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
