"""Check whether held-out thermal-time predictions recover duration slopes."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
THERMAL = ROOT / "data/daily_thermal_response_predictions.csv"
LINEAR = ROOT / "data/daily_thermal_baseline_predictions.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
OUT = ROOT / "data/oof_duration_response_check.csv"


def slope(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 3 or np.ptp(x) == 0:
        return np.nan
    return float(np.polyfit(x, y, 1)[0])


def main():
    response = pd.read_csv(THERMAL)
    response = response[
        response["validation"].eq("chronological")
        & response["model"].eq("Q10 exponential")
        & response["split"].isin(["through_1990", "through_2005"])
    ].drop_duplicates(["station", "year", "bloom_stage"])
    process = response.pivot(index=["station", "year", "split"], columns="bloom_stage",
                             values="predicted_doy").reset_index()
    process["predicted_duration"] = process["Full bloom"] - process["First bloom"]

    linear = pd.read_csv(LINEAR)
    linear = linear[
        linear["validation"].eq("chronological")
        & linear["model"].eq("Station Feb-Mar temperature")
        & linear["split"].isin(["through_1990", "through_2005"])
    ].drop_duplicates(["station", "year", "bloom_stage"])
    temperatures = linear[linear["bloom_stage"].eq("First bloom")][
        ["station", "year", "feb_mar_temp"]
    ]

    pheno = pd.read_csv(PHENOLOGY)
    pheno = pheno.rename(columns={"Site Name": "station", "Year": "year",
                                  "Duration_Days": "observed_duration"})
    paired = process.merge(temperatures, on=["station", "year"], validate="one_to_one")
    paired = paired.merge(pheno[["station", "year", "observed_duration"]],
                          on=["station", "year"], validate="one_to_one")

    rows = []
    for station, group in paired.groupby("station"):
        rows.append({
            "station": station,
            "n_heldout_years": len(group),
            "test_start_year": int(group["year"].min()),
            "test_end_year": int(group["year"].max()),
            "observed_duration_temp_slope_days_per_c": slope(group["feb_mar_temp"], group["observed_duration"]),
            "predicted_duration_temp_slope_days_per_c": slope(group["feb_mar_temp"], group["predicted_duration"]),
            "same_slope_sign": np.sign(slope(group["feb_mar_temp"], group["observed_duration"])) ==
                               np.sign(slope(group["feb_mar_temp"], group["predicted_duration"])),
            "duration_rmse_days": float(np.sqrt(np.mean((group["predicted_duration"] - group["observed_duration"]) ** 2))),
            "duration_mae_days": float(np.mean(np.abs(group["predicted_duration"] - group["observed_duration"]))),
            "predicted_full_before_first_n": int((group["predicted_duration"] < 0).sum()),
        })
    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    print(f"Held-out station count: {len(result)}")
    print(f"Duration slope signs reproduced: {int(result['same_slope_sign'].sum())}/{len(result)}")
    print(f"Spearman slope correlation: {result[['observed_duration_temp_slope_days_per_c', 'predicted_duration_temp_slope_days_per_c']].corr(method='spearman').iloc[0,1]:.3f}")
    print(f"Median duration RMSE: {result['duration_rmse_days'].median():.3f} days")
    print(f"Station predictions with full bloom before first: {int(result['predicted_full_before_first_n'].sum())}")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
