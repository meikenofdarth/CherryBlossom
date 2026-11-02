"""Chronological and leave-one-station-out validation for Step 4.

All thermal-model thresholds and temperature-regression coefficients are
selected using training records only. The station-local tests use expanding
chronological windows. Leave-one-station-out (LOSO) tests pool training sites
within the observed species group, then predict the held-out site with shared
thermal thresholds and a pooled Feb-Mar-temperature baseline.

Run after `jma_chill_forcing_candidates.py`:
    python3 scripts/validate_chill_forcing_models.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jma_chill_forcing_candidates import (
    BASE_DAILY,
    EXTENSION_DAILY,
    PHENOLOGY,
    STATIONS,
    MIN_DAILY_COVERAGE,
    season_arrays,
    read_daily,
    fit_thresholds,
    predictions_for_params,
    rmse,
)


ROOT = Path(__file__).resolve().parents[1]
SCORES_CSV = ROOT / "data" / "jma_chill_forcing_validation_scores.csv"
PREDICTIONS_CSV = ROOT / "data" / "jma_chill_forcing_validation_predictions.csv"
PLOT = ROOT / "plots" / "jma_chill_forcing_validation.png"
TIME_SPLITS = [
    ("train_through_1980", 1980, 1981, 1994),
    ("train_through_1990", 1990, 1991, 2005),
    ("train_through_2005", 2005, 2006, 2024),
]


def load_records():
    daily = read_daily()
    pheno = pd.read_csv(PHENOLOGY, parse_dates=["First_DT"])
    pheno = pheno.loc[
        pheno["Site Name"].isin(STATIONS)
        & pheno["First_DT"].notna()
        & pheno["First_DOY"].notna()
    ].copy()
    pheno["Year"] = pd.to_numeric(pheno["Year"], errors="coerce").astype(int)
    pheno = pheno.loc[pheno["Year"].between(1953, 2024)]
    weather_by_site = {site: group.sort_values("Date")
                       for site, group in daily.groupby("Site Name")}
    grouped = {}
    for station in STATIONS:
        weather = weather_by_site.get(station)
        if weather is None:
            continue
        station_records = []
        selected = pheno.loc[pheno["Site Name"].eq(station)].sort_values("Year")
        for _, bloom in selected.iterrows():
            year = int(bloom["Year"])
            dates, temps, coverage, cold_coverage, spring_coverage = season_arrays(weather, year)
            if coverage < MIN_DAILY_COVERAGE:
                continue
            febmar_mask = (dates.year == year) & np.isin(dates.month, [2, 3])
            febmar_temp = float(np.nanmean(temps[febmar_mask]))
            if not np.isfinite(febmar_temp):
                continue
            station_records.append({
                "station": station,
                "year": year,
                "actual_doy": float(bloom["First_DOY"]),
                "feb_mar_temp": febmar_temp,
                "dates": dates,
                "temps": temps,
                "coverage": coverage,
                "cold_coverage": cold_coverage,
                "spring_coverage": spring_coverage,
                "species": str(bloom["Species"]),
                "species_assumption": bool(bloom.get("Species_Assumption", False)),
                "latitude": float(bloom["Latitude"]),
            })
        if station_records:
            grouped[station] = station_records
    return grouped


def temp_fit_predict(train, test, include_latitude=False):
    train_cols = [np.ones(len(train)), [r["feb_mar_temp"] for r in train]]
    test_cols = [np.ones(len(test)), [r["feb_mar_temp"] for r in test]]
    if include_latitude:
        train_cols.append([r["latitude"] for r in train])
        test_cols.append([r["latitude"] for r in test])
    train_x = np.column_stack(train_cols)
    test_x = np.column_stack(test_cols)
    train_y = np.asarray([r["actual_doy"] for r in train])
    test_y = np.asarray([r["actual_doy"] for r in test])
    beta = np.linalg.lstsq(train_x, train_y, rcond=None)[0]
    return train_x @ beta, test_x @ beta, beta


def add_result(scores, predictions, *, validation, split, station, species_group,
               model, train, test, train_rmse, test_prediction, parameters=None):
    actual_train = np.asarray([r["actual_doy"] for r in train], dtype=float)
    actual_test = np.asarray([r["actual_doy"] for r in test], dtype=float)
    test_prediction = np.asarray(test_prediction, dtype=float)
    parameters = parameters or {}
    scores.append({
        "validation": validation,
        "split": split,
        "heldout_station": station,
        "species_group": species_group,
        "model": model,
        "n_train": len(train),
        "n_test": len(test),
        "train_start_year": min(r["year"] for r in train),
        "train_end_year": max(r["year"] for r in train),
        "test_start_year": min(r["year"] for r in test),
        "test_end_year": max(r["year"] for r in test),
        "train_rmse_days": train_rmse,
        "test_rmse_days": rmse(actual_test, test_prediction),
        "test_mae_days": float(np.mean(np.abs(actual_test - test_prediction))),
        "censored_after_may_n": int(np.sum(test_prediction >= 152.0)),
        **parameters,
    })
    for record, prediction in zip(test, test_prediction):
        predictions.append({
            "validation": validation,
            "split": split,
            "heldout_station": station,
            "species_group": species_group,
            "model": model,
            "year": record["year"],
            "actual_first_bloom_doy": record["actual_doy"],
            "predicted_first_bloom_doy": prediction,
            **parameters,
        })


def species_group(records):
    # Preserve the explicit Yoshino working assumption as a caveat in the
    # pooled LOSO grouping. Known Sargent records are modeled separately.
    sargent = any("sargentii" in r["species"].lower() for r in records)
    return "Sargent" if sargent else "Yoshino group (assumed where unstated)"


def main():
    by_station = load_records()
    scores, predictions = [], []
    # Repeated expanding chronological holdouts, with station-specific
    # calibration performed strictly on each training portion.
    for station, records in by_station.items():
        group = species_group(records)
        for split_name, train_end, test_start, test_end in TIME_SPLITS:
            train = [r for r in records if r["year"] <= train_end]
            test = [r for r in records if test_start <= r["year"] <= test_end]
            if len(train) < 25 or len(test) < 8:
                continue
            train_y = np.asarray([r["actual_doy"] for r in train])
            test_y = np.asarray([r["actual_doy"] for r in test])
            train_temp_fit, test_temp_prediction, _ = temp_fit_predict(train, test)
            add_result(scores, predictions, validation="chronological", split=split_name,
                       station=station, species_group=group, model="Feb-Mar temperature only",
                       train=train, test=test, train_rmse=rmse(train_y, train_temp_fit),
                       test_prediction=test_temp_prediction)
            for kind, label in [("forcing_only", "Forcing only"),
                                ("sequential_chill_forcing", "Sequential chill + forcing")]:
                fitted = fit_thresholds(train, kind)
                train_prediction = fitted["prediction"]
                test_prediction = predictions_for_params(
                    test, kind, fitted["base_temp"], fitted["heat_threshold"],
                    fitted["chill_threshold"],
                )
                params = {
                    "chill_threshold_days": fitted["chill_threshold"],
                    "forcing_base_c": fitted["base_temp"],
                    "forcing_threshold_degree_days": fitted["heat_threshold"],
                }
                add_result(scores, predictions, validation="chronological", split=split_name,
                           station=station, species_group=group, model=label,
                           train=train, test=test, train_rmse=rmse(train_y, train_prediction),
                           test_prediction=test_prediction, parameters=params)

    # Leave one station out. Shared thermal parameters and a pooled climate
    # regression are calibrated using the other stations in the same species
    # group; each held-out station contributes no parameter-tuning years.
    for heldout, test in by_station.items():
        group = species_group(test)
        train = [r for site, records in by_station.items() if site != heldout
                 and species_group(records) == group for r in records]
        if len(train) < 25:
            continue
        train_y = np.asarray([r["actual_doy"] for r in train])
        test_y = np.asarray([r["actual_doy"] for r in test])
        train_fit, test_prediction, _ = temp_fit_predict(train, test)
        add_result(scores, predictions, validation="leave_one_station_out", split="LOSO",
                   station=heldout, species_group=group, model="Pooled Feb-Mar temperature only",
                   train=train, test=test, train_rmse=rmse(train_y, train_fit),
                   test_prediction=test_prediction)
        train_fit, test_prediction, _ = temp_fit_predict(train, test, include_latitude=True)
        add_result(scores, predictions, validation="leave_one_station_out", split="LOSO",
                   station=heldout, species_group=group,
                   model="Pooled Feb-Mar temperature + latitude",
                   train=train, test=test, train_rmse=rmse(train_y, train_fit),
                   test_prediction=test_prediction)
        for kind, label in [("forcing_only", "Forcing only"),
                            ("sequential_chill_forcing", "Sequential chill + forcing")]:
            fitted = fit_thresholds(train, kind)
            test_prediction = predictions_for_params(
                test, kind, fitted["base_temp"], fitted["heat_threshold"],
                fitted["chill_threshold"],
            )
            params = {
                "chill_threshold_days": fitted["chill_threshold"],
                "forcing_base_c": fitted["base_temp"],
                "forcing_threshold_degree_days": fitted["heat_threshold"],
            }
            add_result(scores, predictions, validation="leave_one_station_out", split="LOSO",
                       station=heldout, species_group=group, model=label,
                       train=train, test=test, train_rmse=fitted["rmse"],
                       test_prediction=test_prediction, parameters=params)

    score_frame = pd.DataFrame(scores)
    prediction_frame = pd.DataFrame(predictions)
    score_frame.to_csv(SCORES_CSV, index=False)
    prediction_frame.to_csv(PREDICTIONS_CSV, index=False)
    if not score_frame.empty:
        print("Median test RMSE (days) by validation and model:")
        print(score_frame.groupby(["validation", "model"])["test_rmse_days"]
              .median().round(3).to_string())
        print("\nChronological RMSE by station, split and model:")
        print(score_frame.loc[score_frame.validation.eq("chronological"),
                              ["heldout_station", "split", "model", "n_train", "n_test",
                               "test_rmse_days", "chill_threshold_days",
                               "forcing_base_c", "forcing_threshold_degree_days"]]
              .round(3).to_string(index=False))
        print("\nLOSO RMSE by held-out station and model:")
        print(score_frame.loc[score_frame.validation.eq("leave_one_station_out"),
                              ["heldout_station", "species_group", "model", "n_train", "n_test",
                               "test_rmse_days", "chill_threshold_days",
                               "forcing_base_c", "forcing_threshold_degree_days"]]
              .round(3).to_string(index=False))

        fig, axes = plt.subplots(1, 2, figsize=(16, 6), constrained_layout=True)
        for ax, validation in zip(axes, ["chronological", "leave_one_station_out"]):
            frame = score_frame.loc[score_frame.validation.eq(validation)]
            order = ["Feb-Mar temperature only", "Pooled Feb-Mar temperature only",
                     "Pooled Feb-Mar temperature + latitude",
                     "Forcing only", "Sequential chill + forcing"]
            labels, arrays = [], []
            for model in order:
                values = frame.loc[frame.model.eq(model), "test_rmse_days"].dropna().to_numpy()
                if len(values):
                    labels.append({
                        "Feb-Mar temperature only": "Feb-Mar temp\n(station fit)",
                        "Pooled Feb-Mar temperature only": "Feb-Mar temp\n(pooled)",
                        "Pooled Feb-Mar temperature + latitude": "Feb-Mar temp + lat.\n(pooled)",
                        "Forcing only": "Forcing\nonly",
                        "Sequential chill + forcing": "Chill + forcing\n(sequential)",
                    }[model])
                    arrays.append(values)
            if arrays:
                ax.boxplot(arrays, tick_labels=labels, showmeans=True, manage_ticks=True)
                ax.tick_params(axis="x", labelsize=9)
            ax.set(title=validation.replace("_", " ").title(), ylabel="Held-out RMSE (days)")
            ax.grid(axis="y", alpha=.25)
        fig.suptitle("First-bloom model validation; parameters tuned on training data")
        fig.savefig(PLOT, dpi=180)
        plt.close(fig)
    print(f"Wrote {SCORES_CSV.relative_to(ROOT)}")
    print(f"Wrote {PREDICTIONS_CSV.relative_to(ROOT)}")
    print(f"Wrote {PLOT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
