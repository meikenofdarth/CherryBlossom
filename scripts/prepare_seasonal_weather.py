"""Assemble available JMA daily observations and summarize seasonal coverage.

This script does not fetch data. It combines the existing February--March
20-station table with the available November--May extension and makes the
remaining coverage gaps explicit.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ROOT / "data/jma_daily_observed_streaming.csv",
    ROOT / "data/jma_daily_seasonal_extension.csv",
]
OUTPUT = ROOT / "data/jma_daily_nov_may_available.csv"
COVERAGE = ROOT / "data/jma_daily_nov_may_coverage.csv"
MONTHS = (11, 12, 1, 2, 3, 4, 5)


def expected_days(year: int, month: int) -> int:
    return pd.Period(f"{year}-{month:02d}").days_in_month


def main() -> None:
    parts = []
    for path in SOURCES:
        frame = pd.read_csv(path, parse_dates=["Date"])
        frame["Input File"] = path.name
        parts.append(frame)

    weather = pd.concat(parts, ignore_index=True)
    weather = weather[weather["Month"].isin(MONTHS)].copy()
    weather = weather.sort_values(["Site Name", "Date", "Input File"])

    # Preserve one observation per station-day. If a later source overlaps,
    # prefer the streaming table and report conflicts for manual review.
    conflicts = weather.groupby(["Site Name", "Date"])["Temp"].nunique()
    conflict_keys = conflicts[conflicts > 1]
    if len(conflict_keys):
        raise ValueError(f"Conflicting temperatures for {len(conflict_keys)} station-days")
    weather = weather.drop_duplicates(["Site Name", "Date"], keep="first")
    weather["Season Months"] = "Nov-May"
    weather["Coverage Status"] = "partial: JMA records currently available"
    weather.to_csv(OUTPUT, index=False)

    records = []
    for site, group in weather.groupby("Site Name"):
        for month in MONTHS:
            month_data = group[group["Month"] == month]
            years = sorted(month_data["Year"].unique())
            for year in years:
                days = month_data.loc[month_data["Year"] == year, "Date"].dt.day.nunique()
                expected = expected_days(int(year), month)
                records.append({
                    "Site Name": site,
                    "Year": int(year),
                    "Month": month,
                    "Observed Days": int(days),
                    "Expected Days": expected,
                    "Complete Month": days == expected,
                    "Source Files": ";".join(sorted(month_data.loc[
                        month_data["Year"] == year, "Input File"].unique())),
                })

    coverage = pd.DataFrame(records)
    coverage.to_csv(COVERAGE, index=False)
    summary = (coverage.groupby(["Site Name", "Month"])
               .agg(Years=("Year", "nunique"), Complete_Months=("Complete Month", "sum"),
                    Mean_Days=("Observed Days", "mean"))
               .reset_index())
    print(f"Wrote {len(weather):,} unique station-days to {OUTPUT.relative_to(ROOT)}")
    print(f"Wrote {len(coverage):,} station-month rows to {COVERAGE.relative_to(ROOT)}")
    print("\nYears represented by month and station (min / median / max):")
    print(summary.groupby("Month")["Years"].agg(["min", "median", "max"]).to_string())
    print("\nStations with any data by month:")
    print(summary.groupby("Month")["Site Name"].nunique().to_string())
    print(f"\nIncomplete station-months: {(~coverage['Complete Month']).sum()}")


if __name__ == "__main__":
    main()
