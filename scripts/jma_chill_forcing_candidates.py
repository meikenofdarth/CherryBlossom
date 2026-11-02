"""Construct exploratory forcing-only and sequential chill-forcing models.

Daily temperature inputs are JMA observations. The chill metric is a
transparent *daily-mean proxy*: one chill-day for a date with mean temperature
between 0 and 7 C. It is not equivalent to measured chill hours or dynamic
chill portions. Candidate parameters are fit in-sample here for model
construction only; use the separate chronological/cross-station validation in
Step 4 before making predictive comparisons.

Run after `fetch_jma_daily_streaming.py` has populated the seasonal extension:
    python3 scripts/jma_chill_forcing_candidates.py
"""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
BASE_DAILY = ROOT / "data" / "jma_daily_observed_streaming.csv"
EXTENSION_DAILY = ROOT / "data" / "jma_daily_seasonal_extension.csv"
PHENOLOGY = ROOT / "data" / "station_year_phenology.csv"
OUT_SUMMARY = ROOT / "data" / "jma_chill_forcing_candidates.csv"
OUT_PREDICTIONS = ROOT / "data" / "jma_chill_forcing_candidate_predictions.csv"
OUT_PLOT = ROOT / "plots" / "jma_chill_forcing_candidates.png"
STATIONS = ["Kagoshima", "Fukuoka", "Kyoto", "Nagano", "Yamagata",
            "Aomori", "Asahikawa", "Wakkanai"]
MIN_DAILY_COVERAGE = 0.95
CHILL_THRESHOLDS = [0, 5, 10, 15, 20, 30, 40, 60, 80, 100]
BASE_TEMPERATURES = [0.0, 5.0]
FORCING_THRESHOLDS = np.arange(50.0, 1500.1, 25.0)
NO_CROSSING_DOY = 152.0  # June 1: right-censored by the downloaded weather window.


def normalized_doy(timestamp):
    if (timestamp.month, timestamp.day) == (2, 29):
        return 59.5
    return date(2001, timestamp.month, timestamp.day).timetuple().tm_yday


def read_daily():
    frames = [pd.read_csv(BASE_DAILY, parse_dates=["Date"])]
    if EXTENSION_DAILY.exists():
        frames.append(pd.read_csv(EXTENSION_DAILY, parse_dates=["Date"]))
    daily = pd.concat(frames, ignore_index=True)
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Site Name", "Date", "Temp"])
    daily = daily.sort_values(["Site Name", "Date", "Source"])
    return daily.drop_duplicates(["Site Name", "Date"], keep="last")


def season_arrays(daily_station, year):
    start = pd.Timestamp(year=year - 1, month=11, day=1)
    end = pd.Timestamp(year=year, month=5, day=31)
    expected = pd.date_range(start, end, freq="D")
    indexed = daily_station.set_index("Date")["Temp"].reindex(expected)
    coverage = float(indexed.notna().mean())
    # Keep the cold and spring sections separately auditable.
    cold_mask = (expected.month >= 11) | (expected.month <= 2)
    spring_mask = (expected.month >= 2) & (expected.month <= 5)
    cold_coverage = float(indexed[cold_mask].notna().mean())
    spring_coverage = float(indexed[spring_mask].notna().mean())
    return expected, indexed.to_numpy(dtype=float), coverage, cold_coverage, spring_coverage


def predict_crossing(dates, temps, base_temp, heat_threshold, start_index,
                     chill_end_index=None):
    if chill_end_index is not None:
        start_index = max(start_index, chill_end_index + 1)
    heat = np.maximum(temps[start_index:] - base_temp, 0.0)
    heat = np.where(np.isfinite(heat), heat, 0.0)
    cumulative = np.cumsum(heat)
    crossed = np.flatnonzero(cumulative >= heat_threshold)
    if not len(crossed):
        return NO_CROSSING_DOY
    event_date = dates[start_index + int(crossed[0])]
    return float(normalized_doy(event_date))


def predictions_for_params(records, kind, base_temp, heat_threshold, chill_threshold=None):
    results = []
    for record in records:
        dates = record["dates"]
        temps = record["temps"]
        feb_start = int(np.flatnonzero((dates.year == record["year"]) & (dates.month == 2))[0])
        chill_end_index = None
        if kind == "sequential_chill_forcing":
            chill_end_index = chill_completion_index(temps, int(chill_threshold))
            if chill_end_index is None:
                results.append(NO_CROSSING_DOY)
                continue
        results.append(predict_crossing(dates, temps, base_temp, heat_threshold,
                                        feb_start, chill_end_index))
    return np.asarray(results, dtype=float)


def chill_completion_index(temps, chill_threshold):
    if chill_threshold <= 0:
        return 0
    eligible_chill = np.isfinite(temps) & (temps >= 0.0) & (temps <= 7.0)
    chill_cumulative = np.cumsum(eligible_chill.astype(int))
    crossed_chill = np.flatnonzero(chill_cumulative >= chill_threshold)
    return int(crossed_chill[0]) if len(crossed_chill) else None


def rmse(actual, predicted):
    keep = np.isfinite(actual) & np.isfinite(predicted)
    if not keep.all():
        return np.inf
    return float(np.sqrt(np.mean((actual[keep] - predicted[keep]) ** 2)))


def fit_thresholds(records, kind):
    actual = np.asarray([r["actual_doy"] for r in records], dtype=float)
    best = None
    chill_grid = CHILL_THRESHOLDS if kind == "sequential_chill_forcing" else [None]
    for chill_threshold in chill_grid:
        for base_temp in BASE_TEMPERATURES:
            for heat_threshold in FORCING_THRESHOLDS:
                prediction = predictions_for_params(
                    records, kind, base_temp, float(heat_threshold), chill_threshold
                )
                score = rmse(actual, prediction)
                if best is None or score < best["rmse"]:
                    best = {"kind": kind, "chill_threshold": chill_threshold,
                            "base_temp": base_temp, "heat_threshold": float(heat_threshold),
                            "rmse": score, "prediction": prediction}
    return best


def main():
    daily = read_daily()
    pheno = pd.read_csv(PHENOLOGY, parse_dates=["First_DT"])
    pheno = pheno.loc[pheno["Site Name"].isin(STATIONS)
                      & pheno["First_DT"].notna()].copy()
    pheno["Year"] = pd.to_numeric(pheno["Year"], errors="coerce").astype(int)
    pheno = pheno.loc[pheno["Year"].between(1953, 2024)]
    weather_by_site = {site: group.sort_values("Date") for site, group in daily.groupby("Site Name")}
    summary_rows, prediction_rows = [], []

    for station in STATIONS:
        station_weather = weather_by_site.get(station)
        if station_weather is None:
            continue
        station_pheno = pheno.loc[pheno["Site Name"].eq(station)].sort_values("Year")
        candidate_records = []
        coverage_rows = []
        for _, bloom in station_pheno.iterrows():
            year = int(bloom["Year"])
            dates, temps, coverage, cold_coverage, spring_coverage = season_arrays(station_weather, year)
            bloom_date = pd.Timestamp(bloom["First_DT"])
            bloom_index = np.flatnonzero(dates == bloom_date)
            actual_doy = float(bloom["First_DOY"])
            coverage_rows.append((year, coverage, cold_coverage, spring_coverage))
            if coverage < MIN_DAILY_COVERAGE or not len(bloom_index):
                continue
            candidate_records.append({"station": station, "year": year,
                                      "dates": dates, "temps": temps,
                                      "actual_doy": actual_doy,
                                      "bloom_date": bloom_date})

        if len(candidate_records) < 20:
            print(f"{station}: only {len(candidate_records)} seasons pass coverage; skipped")
            continue

        actual = np.asarray([r["actual_doy"] for r in candidate_records], dtype=float)
        febmar = []
        for record in candidate_records:
            mask = (record["dates"].year == record["year"]) & np.isin(record["dates"].month, [2, 3])
            febmar.append(float(np.nanmean(record["temps"][mask])))
        temp_x = np.column_stack((np.ones(len(febmar)), np.asarray(febmar)))
        temp_beta = np.linalg.lstsq(temp_x, actual, rcond=None)[0]
        temp_prediction = temp_x @ temp_beta

        forcing = fit_thresholds(candidate_records, "forcing_only")
        sequential = fit_thresholds(candidate_records, "sequential_chill_forcing")
        for model in [forcing, sequential]:
            summary_rows.append({
                "station": station,
                "species": str(station_pheno["Species"].mode().iloc[0]) if station_pheno["Species"].notna().any() else "",
                "candidate_seasons": len(station_pheno),
                "complete_weather_seasons": len(candidate_records),
                "window_coverage_min": min(item[1] for item in coverage_rows),
                "window_coverage_median": float(np.median([item[1] for item in coverage_rows])),
                "cold_coverage_median": float(np.median([item[2] for item in coverage_rows])),
                "spring_coverage_median": float(np.median([item[3] for item in coverage_rows])),
                "model": model["kind"],
                "chill_metric": "count of daily mean temperatures in [0,7] C from Nov 1 through chill completion",
                "chill_threshold_days": model["chill_threshold"],
                "forcing_base_c": model["base_temp"],
                "forcing_threshold_degree_days": model["heat_threshold"],
                "in_sample_rmse_days": model["rmse"],
                "predictions_censored_after_may": int(np.sum(model["prediction"] >= NO_CROSSING_DOY)),
                "chill_complete_before_feb1_share": (
                    float(np.mean([
                        (chill_completion_index(r["temps"], int(model["chill_threshold"])) is not None)
                        and dates[chill_completion_index(r["temps"], int(model["chill_threshold"]))].month < 2
                        for r in candidate_records for dates in [r["dates"]]
                    ])) if model["kind"] == "sequential_chill_forcing" and model["chill_threshold"] > 0
                    else np.nan
                ),
                "feb_mar_linear_baseline_in_sample_rmse_days": rmse(actual, temp_prediction),
                "baseline_intercept": float(temp_beta[0]),
                "baseline_feb_mar_slope_days_per_c": float(temp_beta[1]),
            })
            for i, (record, predicted) in enumerate(zip(candidate_records, model["prediction"])):
                prediction_rows.append({
                    "station": station, "year": record["year"],
                    "actual_first_bloom_doy": record["actual_doy"],
                    "model": model["kind"],
                    "predicted_first_bloom_doy": predicted,
                    "chill_threshold_days": model["chill_threshold"],
                    "forcing_base_c": model["base_temp"],
                    "forcing_threshold_degree_days": model["heat_threshold"],
                    "feb_mar_linear_baseline_prediction": float(temp_prediction[i]),
                    "chill_completion_date": (
                        str(record["dates"][chill_index].date())
                        if model["kind"] == "sequential_chill_forcing"
                        and model["chill_threshold"] > 0
                        and (chill_index := chill_completion_index(record["temps"], int(model["chill_threshold"]))) is not None
                        else ""
                    ),
                })

    summary = pd.DataFrame(summary_rows)
    predictions = pd.DataFrame(prediction_rows)
    summary.to_csv(OUT_SUMMARY, index=False)
    predictions.to_csv(OUT_PREDICTIONS, index=False)
    if not predictions.empty:
        fig, axes = plt.subplots(4, 2, figsize=(15, 13), sharey=True,
                                 constrained_layout=True)
        for ax, station in zip(axes.ravel(), STATIONS):
            panel = predictions.loc[predictions["station"].eq(station)]
            if panel.empty:
                ax.set_axis_off()
                continue
            observed = panel.drop_duplicates("year").sort_values("year")
            ax.plot(observed["year"], observed["actual_first_bloom_doy"],
                    color="black", lw=1.6, marker=".", label="Observed")
            for model, color, style in [
                ("forcing_only", "#377eb8", "--"),
                ("sequential_chill_forcing", "#d95f02", "-"),
            ]:
                m = panel.loc[panel["model"].eq(model)].sort_values("year")
                ax.plot(m["year"], m["predicted_first_bloom_doy"],
                        color=color, ls=style, lw=1.2, label=model.replace("_", " "))
            baseline = observed.sort_values("year")
            ax.plot(baseline["year"], baseline["feb_mar_linear_baseline_prediction"],
                    color="#3a923a", ls=":", lw=1.3, label="Feb-Mar linear baseline")
            ax.set_title(station)
            ax.grid(alpha=.2)
            ax.set_xlabel("Bloom year")
            ax.set_ylabel("First bloom (normalized DOY)")
        axes[0, 0].legend(fontsize=8, loc="best")
        fig.suptitle("Exploratory in-sample first-bloom model fits\n"
                     "Thresholds selected over the full record; not validation results")
        fig.savefig(OUT_PLOT, dpi=170)
        plt.close(fig)
    print(f"Daily JMA stations available: {daily['Site Name'].nunique()}")
    print(f"Stations with fitted candidates: {summary['station'].nunique() if len(summary) else 0}")
    if len(summary):
        view = summary[["station", "model", "complete_weather_seasons",
                        "chill_threshold_days", "forcing_base_c",
                        "forcing_threshold_degree_days", "in_sample_rmse_days",
                        "feb_mar_linear_baseline_in_sample_rmse_days"]]
        print(view.round(2).to_string(index=False))
    print(f"Wrote {OUT_SUMMARY.relative_to(ROOT)}")
    print(f"Wrote {OUT_PREDICTIONS.relative_to(ROOT)}")
    print(f"Wrote {OUT_PLOT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
