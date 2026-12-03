"""Compare station-specific JMA March and February--March bloom regressions.

Annual JMA target taxa are kept in separate station strata. The three holdout
windows follow the existing project thermal-model comparison. RMSE is primary;
predictive R2 is centered on each held-out stratum's observed mean.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "station_march_temperature_model_scores.csv"
SPLITS = [
    ("through_1980", 1980, 1981, 1994),
    ("through_1990", 1990, 1991, 2005),
    ("through_2005", 2005, 2006, 2024),
]


def fit_predict(train_x, train_y, test_x):
    """Fit simple OLS with an intercept and return test predictions and slope."""
    slope, intercept = np.polyfit(np.asarray(train_x), np.asarray(train_y), 1)
    return intercept + slope * np.asarray(test_x), slope


def scores(observed, predicted):
    observed = np.asarray(observed, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    error = observed - predicted
    sst = np.square(observed - observed.mean()).sum()
    r2 = np.nan if sst == 0 else 1 - np.square(error).sum() / sst
    return float(np.sqrt(np.mean(np.square(error)))), float(r2)


def main():
    weather = pd.read_csv(DATA / "station_year_weather_jma.csv")
    taxa = pd.read_csv(DATA / "station_year_species_audit.csv")
    merged = weather.merge(
        taxa[
            [
                "Site Name",
                "Year",
                "First_Bloom_Assigned_Target_Taxon",
                "Full_Bloom_Assigned_Target_Taxon",
            ]
        ],
        on=["Site Name", "Year"],
        how="left",
        validate="one_to_one",
    )
    if merged["First_Bloom_Assigned_Target_Taxon"].isna().any():
        raise ValueError("Some weather station-years lack annual JMA taxon assignments")

    rows = []
    for stage, date_col, doy_col, taxon_col in [
        (
            "First bloom",
            "First_Bloom_Date",
            "First_DOY",
            "First_Bloom_Assigned_Target_Taxon",
        ),
        (
            "Full bloom",
            "Full_Bloom_Date",
            "Full_DOY",
            "Full_Bloom_Assigned_Target_Taxon",
        ),
    ]:
        for (station, taxon), group in merged.groupby(
            ["Site Name", taxon_col], dropna=False
        ):
            group = group.dropna(subset=[date_col, doy_col, "Mar_Temp", "Feb_Mar_Temp"]).copy()
            if len(group) < 3:
                continue
            group["Year"] = group["Year"].astype(int)
            full_rmse, full_r2 = scores(
                group[doy_col],
                fit_predict(group["Mar_Temp"], group[doy_col], group["Mar_Temp"])[0],
            )
            base = {
                "station": station,
                "stage": stage,
                "assigned_target_taxon": taxon,
                "n_all": len(group),
                "first_year": int(group["Year"].min()),
                "last_year": int(group["Year"].max()),
                "march_in_sample_rmse_days": full_rmse,
                "march_in_sample_r2": full_r2,
            }

            for split_name, train_end, test_start, test_end in SPLITS:
                train = group[group["Year"] <= train_end]
                test = group[group["Year"].between(test_start, test_end)]
                row = {
                    **base,
                    "split": split_name,
                    "train_end_year": train_end,
                    "test_start_year": test_start,
                    "test_end_year": test_end,
                    "n_train": len(train),
                    "n_test": len(test),
                    "test_first_year": int(test["Year"].min()) if len(test) else np.nan,
                    "test_last_year": int(test["Year"].max()) if len(test) else np.nan,
                }
                for model, xcol in [
                    ("march", "Mar_Temp"),
                    ("feb_mar_mean", "Feb_Mar_Temp"),
                ]:
                    if len(train) < 3 or len(test) < 2:
                        row[f"{model}_test_rmse_days"] = np.nan
                        row[f"{model}_test_predictive_r2"] = np.nan
                        row[f"{model}_slope_days_per_c"] = np.nan
                        continue
                    prediction, slope = fit_predict(
                        train[xcol], train[doy_col], test[xcol]
                    )
                    rmse, r2 = scores(test[doy_col], prediction)
                    row[f"{model}_test_rmse_days"] = rmse
                    row[f"{model}_test_predictive_r2"] = r2
                    row[f"{model}_slope_days_per_c"] = slope
                rows.append(row)

    result = pd.DataFrame(rows).sort_values(
        ["split", "station", "stage", "assigned_target_taxon"]
    )
    result.to_csv(OUT, index=False, float_format="%.6f")
    print(f"Saved {len(result)} station-stage-taxon-fold rows to {OUT.relative_to(ROOT)}")
    full_fit = result.drop_duplicates(["station", "stage", "assigned_target_taxon"])
    print("\nFull-record March in-sample R2 medians:")
    print(full_fit.groupby("stage")["march_in_sample_r2"].median().round(3).to_string())
    print("\nChronological holdout medians by stage and split:")
    valid = result.dropna(subset=["march_test_rmse_days"])
    for (stage, split), frame in valid.groupby(["stage", "split"]):
        print(
            f"  {stage} / {split}: n={len(frame)}; "
            f"March RMSE={frame['march_test_rmse_days'].median():.3f}, "
            f"predictive R2={frame['march_test_predictive_r2'].median():.3f}; "
            f"Feb-Mar RMSE={frame['feb_mar_mean_test_rmse_days'].median():.3f}, "
            f"predictive R2={frame['feb_mar_mean_test_predictive_r2'].median():.3f}"
        )


if __name__ == "__main__":
    main()
