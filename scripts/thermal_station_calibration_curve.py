"""Measure local bloom years needed to calibrate a new station threshold."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fit_daily_thermal_response import (  # noqa: E402
    fit_law, rate_values, records_by_stage, start_index, thresholds,
    predict,
)
from validate_daily_thermal_baseline import fit_predict  # noqa: E402

OUT = ROOT / "data/thermal_station_calibration_scores.csv"
SUMMARY = ROOT / "data/thermal_station_calibration_summary.csv"
CALIBRATION_YEARS = [0, 1, 2, 5, 10, 20]
LABELS = {
    "degree_day": "Calibrated degree-day",
    "q10_exponential": "Q10 exponential",
    "sigmoid": "Sigmoid response",
    "monotone_spline": "Learned monotone spline",
}


def station_threshold(model, records):
    accumulated = []
    for row in records:
        begin = start_index(row, model["start"])
        rate = rate_values(model, row["temps"][begin:row["event_index"] + 1])
        accumulated.append(float(np.sum(rate)))
    return float(np.mean(accumulated))


def main():
    by_stage = records_by_stage()
    rows = []
    for stage, records in by_stage.items():
        stations = sorted({r["station"] for r in records})
        for heldout in stations:
            local = sorted([r for r in records if r["station"] == heldout], key=lambda r: r["year"])
            pooled_train = [r for r in records if r["station"] != heldout]
            if len(local) < 25 or len(pooled_train) < 100:
                continue
            models = fit_law(pooled_train)
            pooled_thresholds = {kind: thresholds(model, pooled_train)[1]
                                 for kind, model in models.items()}
            # Keep the final test years identical across calibration sizes.
            # Calibration uses only the earliest local years; the 20-year
            # prefix is never scored.
            test = local[max(CALIBRATION_YEARS):]
            if len(test) < 8:
                continue
            pooled_linear, _ = fit_predict(pooled_train, test, include_latitude=True)
            actual = np.array([row["actual_doy"] for row in test])
            linear_error = pooled_linear - actual
            rows.append({
                "heldout_station": heldout,
                "bloom_stage": stage,
                "response_law": "Pooled Feb-Mar temperature + latitude",
                "selected_start": "",
                "calibration_years": 0,
                "n_test": len(test),
                "calibration_start_year": np.nan,
                "calibration_end_year": np.nan,
                "test_start_year": test[0]["year"],
                "test_end_year": test[-1]["year"],
                "estimated_F_star": np.nan,
                "test_rmse_days": float(np.sqrt(np.mean(linear_error ** 2))),
                "test_mae_days": float(np.mean(np.abs(linear_error))),
                "test_bias_days": float(np.mean(linear_error)),
                "censored_after_may": 0,
                "training_objective": np.nan,
            })
            for kind, model in models.items():
                for n_cal in CALIBRATION_YEARS:
                    calibration = local[:n_cal]
                    f_star = (pooled_thresholds[kind] if n_cal == 0
                              else station_threshold(model, calibration))
                    pred = np.array([predict(model, row, f_star) for row in test])
                    error = pred - actual
                    rows.append({
                        "heldout_station": heldout,
                        "bloom_stage": stage,
                        "response_law": LABELS[kind],
                        "selected_start": model["start"],
                        "calibration_years": n_cal,
                        "n_test": len(test),
                        "calibration_start_year": calibration[0]["year"] if calibration else np.nan,
                        "calibration_end_year": calibration[-1]["year"] if calibration else np.nan,
                        "test_start_year": test[0]["year"],
                        "test_end_year": test[-1]["year"],
                        "estimated_F_star": f_star,
                        "test_rmse_days": float(np.sqrt(np.mean(error ** 2))),
                        "test_mae_days": float(np.mean(np.abs(error))),
                        "test_bias_days": float(np.mean(error)),
                        "censored_after_may": int(np.sum(pred >= 152.)),
                        "training_objective": model["objective"],
                    })

    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    baseline = result[result["response_law"].eq("Pooled Feb-Mar temperature + latitude")]
    rng = np.random.default_rng(20261005)
    summaries = []
    process = result[~result["response_law"].eq("Pooled Feb-Mar temperature + latitude")]
    for (stage, law, n_cal), group in process.groupby(
            ["bloom_stage", "response_law", "calibration_years"]):
        paired = group.merge(
            baseline[["heldout_station", "bloom_stage", "test_rmse_days"]]
                .rename(columns={"test_rmse_days": "baseline_rmse_days"}),
            on=["heldout_station", "bloom_stage"], validate="one_to_one")
        difference = (paired["test_rmse_days"] - paired["baseline_rmse_days"]).to_numpy()
        draws = np.median(difference[rng.integers(0, len(difference),
                                                   size=(5000, len(difference)))], axis=1)
        summaries.append({
            "bloom_stage": stage,
            "response_law": law,
            "calibration_years": n_cal,
            "heldout_stations": len(paired),
            "median_process_rmse_days": paired["test_rmse_days"].median(),
            "median_baseline_rmse_days": paired["baseline_rmse_days"].median(),
            "median_paired_rmse_difference_days": np.median(difference),
            "difference_ci_low": np.quantile(draws, .025),
            "difference_ci_high": np.quantile(draws, .975),
        })
    summary = pd.DataFrame(summaries)
    summary.to_csv(SUMMARY, index=False)
    print("Median held-out RMSE by local calibration history:")
    print(result.groupby(["bloom_stage", "response_law", "calibration_years"])
          ["test_rmse_days"].median().round(3).to_string())
    print(f"\nWrote {OUT.relative_to(ROOT)} ({len(result)} station/fold scores)")
    print(f"Wrote paired station-bootstrap summary: {SUMMARY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
