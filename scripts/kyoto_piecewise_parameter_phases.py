"""Test phase-specific bloom-temperature parameters with smooth transitions.

This is an empirical regression analogue of the phasewise parameter changes
in Sunny, Balakrishnan, and Kurths (2023), not their CO2 logistic ODE. Kyoto
full-bloom DOY is regressed on year and observed March temperature. A model can
have zero, one, or two logistic transitions; each transition changes the level,
time trend, and temperature slope together. Transition timing and width are
selected from training years by AICc, then held-out later years are scored.
"""

from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCORE_OUT = DATA / "kyoto_piecewise_phase_model_scores.csv"
PRED_OUT = DATA / "kyoto_piecewise_phase_model_predictions.csv"

CUTOFFS = [1960, 1970, 1980, 1990]
TRANSITION_COUNTS = [0, 1, 2]
MIN_PHASE_OBSERVATIONS = 15
SCALE_GRID_YEARS = [2.0, 5.0, 10.0, 20.0, 40.0]


def design_matrix(year, temp, year_center, temp_center, transitions):
    """Build baseline trend/temperature terms and smoothly shifted terms."""
    year = np.asarray(year, dtype=float)
    temp = np.asarray(temp, dtype=float)
    u = (year - year_center) / 10.0
    tc = temp - temp_center
    columns = [np.ones(len(year)), u, tc]
    for midpoint, scale in transitions:
        ramp = expit((year - midpoint) / scale)
        columns.extend([ramp, ramp * u, ramp * tc])
    return np.column_stack(columns)


def aicc(rss, n, k):
    rss = max(float(rss), 1e-12)
    if n <= k + 1:
        return np.inf
    base = n * np.log(rss / n) + 2 * k
    return float(base + 2 * k * (k + 1) / (n - k - 1))


def fit_phase_model(year, temp, bloom, n_transitions):
    """Select transition locations/scales on a training sample by AICc."""
    year = np.asarray(year, dtype=float)
    temp = np.asarray(temp, dtype=float)
    bloom = np.asarray(bloom, dtype=float)
    n = len(year)
    ycenter = float(year.mean())
    tcenter = float(temp.mean())
    k_eff = 3 + 5 * n_transitions  # regression coefficients + midpoint/scale pairs

    if n_transitions == 0:
        candidates = [()]
    else:
        breaks = range(MIN_PHASE_OBSERVATIONS, n - MIN_PHASE_OBSERVATIONS + 1)
        candidates = []
        for indices in combinations(breaks, n_transitions):
            edges = (0,) + indices + (n,)
            if any((edges[j + 1] - edges[j]) < MIN_PHASE_OBSERVATIONS
                   for j in range(len(edges) - 1)):
                continue
            mids = tuple(float((year[j - 1] + year[j]) / 2) for j in indices)
            candidates.append(mids)
        if not candidates:
            raise ValueError(f"No {n_transitions}-transition candidates for n={n}")

    best = None
    # Recreate the product for every midpoint tuple without materializing a
    # large candidate list of full parameter combinations.
    for midpoints in candidates:
        scale_sets = [()] if n_transitions == 0 else product(
            SCALE_GRID_YEARS, repeat=n_transitions
        )
        for scales in scale_sets:
            transitions = tuple(zip(midpoints, scales))
            X = design_matrix(year, temp, ycenter, tcenter, transitions)
            coefficients = np.linalg.lstsq(X, bloom, rcond=None)[0]
            residual = bloom - X @ coefficients
            rss = float(residual @ residual)
            score = aicc(rss, n, k_eff)
            if best is None or score < best[0]:
                best = (score, rss, coefficients, transitions, X)

    score, rss, coefficients, transitions, X = best
    fit = {
        "n_transitions": n_transitions,
        "n_train": n,
        "train_aicc": score,
        "train_rss": rss,
        "train_rmse_days": float(np.sqrt(rss / n)),
        "train_r2": float(1 - rss / np.sum((bloom - bloom.mean()) ** 2)),
        "year_center": ycenter,
        "temperature_center": tcenter,
        "coefficients": coefficients,
        "transitions": transitions,
        "effective_parameter_count": k_eff,
    }
    return fit


def predict(fit, year, temp):
    X = design_matrix(
        year,
        temp,
        fit["year_center"],
        fit["temperature_center"],
        fit["transitions"],
    )
    return X @ fit["coefficients"]


def transition_outputs(fit):
    row = {
        "n_transitions": fit["n_transitions"],
        "train_aicc": fit["train_aicc"],
        "train_rmse_days": fit["train_rmse_days"],
        "train_r2": fit["train_r2"],
        "effective_parameter_count": fit["effective_parameter_count"],
    }
    for i, (midpoint, scale) in enumerate(fit["transitions"], start=1):
        row[f"transition_{i}_midpoint_year"] = midpoint
        row[f"transition_{i}_scale_years"] = scale
        row[f"transition_{i}_10_90_years"] = 4.394449 * scale
    beta = fit["coefficients"][2]
    trend = fit["coefficients"][1]
    row["initial_temp_slope_days_per_c"] = beta
    row["initial_trend_days_per_decade"] = trend
    for i in range(fit["n_transitions"]):
        offset = 3 + 3 * i
        beta += fit["coefficients"][offset + 2]
        trend += fit["coefficients"][offset + 1]
        row[f"phase_{i + 2}_temp_slope_days_per_c"] = beta
        row[f"phase_{i + 2}_trend_days_per_decade"] = trend
    return row


def load_kyoto_pair():
    flower = pd.read_csv(DATA / "kyoto2010flower.txt", comment="#", sep="\t")
    weather = pd.read_csv(DATA / "kyoto2010temp.txt", comment="#", sep="\t")
    flower["DOY"] = pd.to_numeric(flower["DOY"], errors="coerce")
    weather["tempobs"] = pd.to_numeric(weather["tempobs"], errors="coerce")
    paired = flower[["age_CE", "DOY"]].merge(
        weather[["age_CE", "tempobs"]], on="age_CE", validate="one_to_one"
    )
    paired = paired.dropna().loc[lambda x: x.tempobs > -100].sort_values("age_CE")
    return (
        paired.age_CE.to_numpy(float),
        paired.tempobs.to_numpy(float),
        paired.DOY.to_numpy(float),
    )


def main():
    year, temp, bloom = load_kyoto_pair()
    scores = []
    predictions = []
    for cutoff in CUTOFFS:
        train = year <= cutoff
        test = year > cutoff
        if train.sum() < 2 * MIN_PHASE_OBSERVATIONS or test.sum() < 10:
            continue
        for n_transitions in TRANSITION_COUNTS:
            fit = fit_phase_model(year[train], temp[train], bloom[train], n_transitions)
            yhat_test = predict(fit, year[test], temp[test])
            error = bloom[test] - yhat_test
            sst = float(np.sum((bloom[test] - bloom[test].mean()) ** 2))
            row = {
                "training_cutoff_year": cutoff,
                "training_first_year": int(year[train].min()),
                "training_last_year": int(year[train].max()),
                "test_first_year": int(year[test].min()),
                "test_last_year": int(year[test].max()),
                "n_test": int(test.sum()),
                "test_rmse_days": float(np.sqrt(np.mean(error**2))),
                "test_mae_days": float(np.mean(np.abs(error))),
                "test_bias_days": float(np.mean(error)),
                "test_predictive_r2": float(1 - np.sum(error**2) / sst),
                **transition_outputs(fit),
            }
            scores.append(row)
            for yi, ti, actual, predicted in zip(
                year[test], temp[test], bloom[test], yhat_test
            ):
                predictions.append({
                    "training_cutoff_year": cutoff,
                    "n_transitions": n_transitions,
                    "year": yi,
                    "observed_march_temperature_c": ti,
                    "observed_full_bloom_doy": actual,
                    "predicted_full_bloom_doy": predicted,
                    "error_days": actual - predicted,
                })

    score_frame = pd.DataFrame(scores)
    pred_frame = pd.DataFrame(predictions)
    score_frame.to_csv(SCORE_OUT, index=False, float_format="%.6f")
    pred_frame.to_csv(PRED_OUT, index=False, float_format="%.6f")
    print(f"Paired Kyoto years: {len(year)} ({int(year.min())}–{int(year.max())})")
    print("Chronological results (breakpoints/scales selected on training years by AICc):")
    cols = [
        "training_cutoff_year", "n_transitions", "n_test", "train_aicc",
        "test_rmse_days", "test_predictive_r2", "transition_1_midpoint_year",
        "transition_2_midpoint_year", "transition_1_10_90_years",
        "transition_2_10_90_years",
    ]
    print(score_frame.reindex(columns=cols).round(3).to_string(index=False))
    print(f"Saved {SCORE_OUT.relative_to(ROOT)} and {PRED_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
