"""Compare fixed, training-defined temperature windows for bloom duration.

Window boundaries use each station's median 1954--1990 first/full bloom dates;
held-out bloom dates do not define the temperature summaries. Slopes are
descriptive on post-1990 observations and are not causal estimates.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
STATIONS = ROOT / "data/jma_daily_station_ids.csv"
OUT = ROOT / "data/station_seasonal_window_slopes.csv"
TRAIN_END = 1990
TEST_START = 1991
TEST_END = 2024


def climatology_date(series):
    values = pd.to_datetime(series, errors="coerce").dropna()
    # Use a non-leap reference year so the calendar window is identical by year.
    ref = pd.to_datetime(values.dt.strftime("2001-%m-%d"), errors="coerce")
    median = int(ref.dt.dayofyear.median())
    return pd.Timestamp("2001-01-01") + pd.Timedelta(days=median - 1)


def ols_slope(y, x, year=None):
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    design = [np.ones(len(x)), x]
    if year is not None:
        design.append(np.asarray(year, dtype=float) - np.mean(year))
    return float(np.linalg.lstsq(np.column_stack(design), y, rcond=None)[0][1])


def mean_for_window(weather, start, end):
    expected = pd.date_range(start, end, freq="D")
    values = weather.reindex(expected)
    return float(values.mean()) if values.notna().mean() >= .95 else np.nan


def main():
    ph = pd.read_csv(PHENOLOGY)
    ph["Year"] = pd.to_numeric(ph["Year"], errors="coerce")
    for col in ["First_DT", "Full_DT"]:
        ph[col] = pd.to_datetime(ph[col], errors="coerce")
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date", "Temp"])
    weather = {site: group.set_index("Date")["Temp"].sort_index()
               for site, group in daily.groupby("Site Name")}
    output = []
    for site in pd.read_csv(STATIONS)["Site Name"]:
        obs = ph[ph["Site Name"].eq(site)]
        hist = obs[obs["Year"].between(1954, TRAIN_END)]
        if site not in weather or hist["First_DT"].notna().sum() < 15:
            continue
        first_ref = climatology_date(hist["First_DT"])
        full_ref = climatology_date(hist["Full_DT"])
        offsets = {
            "legacy_Feb_Mar": None,
            "Nov_to_climatological_first": (pd.Timestamp("2001-11-01"), first_ref),
            "last_30d_before_climatological_first": (first_ref - pd.Timedelta(days=30), first_ref - pd.Timedelta(days=1)),
            "climatological_first_to_full": (first_ref, full_ref),
        }
        for _, row in obs[obs["Year"].between(TEST_START, TEST_END)].iterrows():
            year = int(row["Year"])
            if pd.isna(row["Duration_Days"]):
                continue
            station_weather = weather[site]
            monthly = station_weather.loc[(station_weather.index.year == year) &
                                          station_weather.index.month.isin([2, 3])]
            temps = {"legacy_Feb_Mar": float(monthly.mean()) if len(monthly) >= 50 else np.nan}
            for name, (start_ref, end_ref) in list(offsets.items())[1:]:
                start = pd.Timestamp(year=year - 1 if start_ref.month >= 11 else year,
                                     month=start_ref.month, day=start_ref.day)
                end = pd.Timestamp(year=year, month=end_ref.month, day=end_ref.day)
                temps[name] = mean_for_window(station_weather, start, end)
            for window, temp in temps.items():
                if np.isfinite(temp):
                    output.append({"station":site, "year":year, "window":window,
                                   "temperature_c":temp,
                                   "duration_days":float(row["Duration_Days"]),
                                   "first_doy":float(row["First_DOY"]),
                                   "full_doy":float(row["Full_DOY"]),
                                   "window_train_end":TRAIN_END})

    data = pd.DataFrame(output)
    data.to_csv(ROOT / "data/station_seasonal_window_panel.csv", index=False)
    summary = []
    for (site, window), group in data.groupby(["station", "window"]):
        summary.append({
            "station":site, "window":window, "n_years":len(group),
            "first_year":int(group.year.min()), "last_year":int(group.year.max()),
            "duration_slope_days_per_c":ols_slope(group.duration_days, group.temperature_c),
            "duration_slope_year_adjusted":ols_slope(group.duration_days, group.temperature_c, group.year),
            "correlation":group.duration_days.corr(group.temperature_c),
        })
    result = pd.DataFrame(summary)
    result.to_csv(OUT, index=False)
    print("Kyoto and Wakkanai duration slopes by fixed window:")
    print(result[result.station.isin(["Kyoto", "Wakkanai"])]
          [["station", "window", "n_years", "duration_slope_days_per_c", "duration_slope_year_adjusted"]]
          .sort_values(["station", "window"]).round(3).to_string(index=False))
    print(f"\nAll station-window summaries: {OUT.relative_to(ROOT)}")
    print(f"Matched panel: data/station_seasonal_window_panel.csv ({len(data)} rows)")


if __name__ == "__main__":
    main()
