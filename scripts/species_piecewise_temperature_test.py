"""Compare temperature-coupled and trend-only piecewise sigmoid models.

Annual bloom dates are joined to official JMA target-taxon assignments and
observed JMA March temperatures. Models are scored on later years only. The
two-phase sigmoid is a paper-inspired empirical curve, not the paper's CO2 ODE.
"""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.special import expit


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCORE_OUT = DATA / "species_piecewise_temperature_scores.csv"
PRED_OUT = DATA / "species_piecewise_temperature_predictions.csv"
SPLITS = [(1980, 1981, 1994), (1990, 1991, 2005), (2005, 2006, 2024)]
MIN_TRAIN = 25
MIN_TEST = 8
MIN_PHASE = 12
SCALES = [3.0, 8.0, 15.0]


def metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    error = actual - predicted
    sst = np.square(actual - actual.mean()).sum()
    return {
        "test_rmse_days": float(np.sqrt(np.mean(error**2))),
        "test_mae_days": float(np.mean(np.abs(error))),
        "test_bias_days": float(error.mean()),
        "test_predictive_r2": float(1 - np.square(error).sum() / sst) if sst > 0 else np.nan,
    }


def temperature_anomaly(train_year, train_temp, all_year, all_temp):
    """Remove a linear March-temperature trend estimated on training years."""
    center = float(np.mean(train_year))
    slope, intercept = np.polyfit(train_year - center, train_temp, 1)
    expected = intercept + slope * (all_year - center)
    return all_temp - expected, float(slope), float(intercept)


def sigmoid(t, p):
    c0, amp, steep, center = p
    return c0 + amp * np.tanh(steep * (t - center))


def fit_one_phase(year, bloom, anomaly=None):
    start = float(year.min())
    t = (year - start) / 10.0
    use_temp = anomaly is not None
    trend = float(np.polyfit(t, bloom, 1)[0])
    amp0 = np.sign(trend) * max(float(np.ptp(bloom)) / 2, 1.0)
    lower = [float(bloom.min() - 20), -60.0, 0.005, float(t.min() - 1)] + ([-30.0] if use_temp else [])
    upper = [float(bloom.max() + 20), 60.0, 1.5, float(t.max() + 1)] + ([30.0] if use_temp else [])

    def residual(p):
        pred = sigmoid(t, p[:4])
        if use_temp:
            pred = pred + p[4] * anomaly
        return pred - bloom

    fits = []
    for center_fraction, steep in product((0.25, 0.5, 0.75), (0.08, 0.35)):
        p0 = [float(np.median(bloom)), amp0, steep,
              float(t.min() + center_fraction * np.ptp(t))]
        if use_temp:
            p0.append(0.0)
        fits.append(least_squares(residual, p0, bounds=(lower, upper), max_nfev=1500))
    fit = min(fits, key=lambda result: float(result.fun @ result.fun))
    return {"params": fit.x, "start_year": start, "use_temp": use_temp,
            "rss": float(fit.fun @ fit.fun), "k": 5 if use_temp else 4}


def predict_one(fit, year, anomaly=None):
    t = (np.asarray(year, dtype=float) - fit["start_year"]) / 10.0
    pred = sigmoid(t, fit["params"][:4])
    if fit["use_temp"]:
        pred += fit["params"][4] * np.asarray(anomaly, dtype=float)
    return pred


def aicc(rss, n, k):
    if n <= k + 1:
        return np.inf
    base = n * np.log(max(rss, 1e-12) / n) + 2 * k
    return float(base + 2 * k * (k + 1) / (n - k - 1))


def fit_two_phase(year, bloom, anomaly=None):
    """Fit a smoothly blended pair of tanh curves; choose transition by AICc."""
    year = np.asarray(year, dtype=float)
    bloom = np.asarray(bloom, dtype=float)
    anomaly_array = None if anomaly is None else np.asarray(anomaly, dtype=float)
    n = len(year)
    use_temp = anomaly is not None
    low, high = float(np.min(bloom) - 20), float(np.max(bloom) + 20)
    # Candidate breakpoints leave at least MIN_PHASE observations on both sides.
    positions = sorted(set([
        max(MIN_PHASE, int(round(n * q)))
        for q in (0.40, 0.50, 0.60)
        if int(round(n * q)) >= MIN_PHASE and n - int(round(n * q)) >= MIN_PHASE
    ]))
    if not positions:
        return None
    k = 13 if use_temp else 10  # curve parameters, transition, anomaly trend, temperature effect
    best = None
    for pos, scale in product(positions, SCALES):
        midpoint = float((year[pos - 1] + year[pos]) / 2)
        ramp = expit((year - midpoint) / scale)
        t = (year - year.min()) / 10.0
        t_mid = (midpoint - year.min()) / 10.0
        idx1, idx2 = np.arange(n) < pos, np.arange(n) >= pos
        initial = []
        for mask in (idx1, idx2):
            yy, tt = bloom[mask], t[mask]
            local_trend = float(np.polyfit(tt, yy, 1)[0]) if len(yy) > 1 else -0.1
            amp0 = np.sign(local_trend) * max(float(np.ptp(yy)) / 2, 1.0)
            initial.extend([float(np.mean(yy)), amp0, 0.2, float(np.median(tt))])
        if use_temp:
            initial.append(0.0)

        def residual(p):
            pred = (1 - ramp) * sigmoid(t, p[:4]) + ramp * sigmoid(t, p[4:8])
            if use_temp:
                pred += p[8] * anomaly_array
            return pred - bloom

        lower = [low, -60, 0.005, float(t.min() - 1),
                 low, -60, 0.005, float(t_mid - 1)]
        upper = [high, 60, 1.5, float(t_mid + 1),
                 high, 60, 1.5, float(t.max() + 1)]
        if use_temp:
            lower += [-30]
            upper += [30]
        fits = []
        for steep in (0.08, 0.35, 0.9):
            start = initial.copy()
            start[2], start[6] = steep, steep
            fits.append(least_squares(residual, start, bounds=(lower, upper), max_nfev=1800))
        fit = min(fits, key=lambda result: float(result.fun @ result.fun))
        rss = float(fit.fun @ fit.fun)
        score = aicc(rss, n, k)
        if best is None or score < best["train_aicc"]:
            best = {
                "params": fit.x, "use_temp": use_temp, "midpoint": midpoint,
                "scale": float(scale), "train_rss": rss,
                "train_aicc": score, "k": k,
            }
    return best


def predict_two(fit, year, anomaly=None, origin_year=None):
    year = np.asarray(year, dtype=float)
    t = (year - origin_year) / 10.0
    ramp = expit((year - fit["midpoint"]) / fit["scale"])
    p = fit["params"]
    pred = (1 - ramp) * sigmoid(t, p[:4]) + ramp * sigmoid(t, p[4:8])
    if fit["use_temp"]:
        pred += p[8] * np.asarray(anomaly, dtype=float)
    return pred


def main():
    weather = pd.read_csv(DATA / "station_year_weather_jma.csv")
    species = pd.read_csv(DATA / "station_year_species_audit.csv")
    data = weather.merge(
        species[["Site Name", "Year", "First_Bloom_Assigned_Target_Taxon",
                 "Full_Bloom_Assigned_Target_Taxon"]],
        on=["Site Name", "Year"], how="left", validate="one_to_one",
    )
    if data[["First_Bloom_Assigned_Target_Taxon", "Full_Bloom_Assigned_Target_Taxon"]].isna().any().any():
        raise ValueError("Some weather station-years lack official annual target-taxon assignments")
    rows, prediction_rows = [], []
    for stage, doy_col, taxon_col in [
        ("First bloom", "First_DOY", "First_Bloom_Assigned_Target_Taxon"),
        ("Full bloom", "Full_DOY", "Full_Bloom_Assigned_Target_Taxon"),
    ]:
        for (station, taxon), group in data.groupby(["Site Name", taxon_col], dropna=False):
            group = group.dropna(subset=["Year", doy_col, "Mar_Temp"]).sort_values("Year").copy()
            if len(group) < 30:
                continue
            group["Year"] = group["Year"].astype(int)
            for cutoff, test_start, test_end in SPLITS:
                train = group[group.Year <= cutoff]
                test = group[group.Year.between(test_start, test_end)]
                if len(train) < MIN_TRAIN or len(test) < MIN_TEST:
                    continue
                ytr, yte = train[doy_col].to_numpy(float), test[doy_col].to_numpy(float)
                tr_year, te_year = train.Year.to_numpy(float), test.Year.to_numpy(float)
                tr_temp, te_temp = train.Mar_Temp.to_numpy(float), test.Mar_Temp.to_numpy(float)
                all_year = np.r_[tr_year, te_year]
                all_temp = np.r_[tr_temp, te_temp]
                anomaly, temp_trend, temp_intercept = temperature_anomaly(
                    tr_year, tr_temp, all_year, all_temp
                )
                atr, ate = anomaly[:len(train)], anomaly[len(train):]
                model_preds = {}
                # Existing project benchmark: station/taxon-specific linear March model.
                beta, alpha = np.polyfit(tr_temp, ytr, 1)
                model_preds["linear_march"] = alpha + beta * te_temp
                linear_rss = float(np.square(ytr - (alpha + beta * tr_temp)).sum())
                rows.append({
                    "station": station, "stage": stage, "assigned_target_taxon": taxon,
                    "cutoff_year": cutoff, "test_start_year": test_start,
                    "test_end_year": test_end, "n_train": len(train), "n_test": len(test),
                    "model": "linear_march", "train_aicc": aicc(linear_rss, len(train), 2),
                    "march_slope_days_per_c": beta,
                    **metrics(yte, model_preds["linear_march"]),
                })

                for label, temp_adjusted in [("sigmoid_trend", False),
                                              ("sigmoid_plus_temp_anomaly", True)]:
                    fit = fit_one_phase(tr_year, ytr, atr if temp_adjusted else None)
                    model_preds[label] = predict_one(fit, te_year, ate if temp_adjusted else None)
                    aicc_value = aicc(fit["rss"], len(train), fit["k"] + (2 if temp_adjusted else 0))
                    rows.append({
                        "station": station, "stage": stage, "assigned_target_taxon": taxon,
                        "cutoff_year": cutoff, "test_start_year": test_start,
                        "test_end_year": test_end, "n_train": len(train), "n_test": len(test),
                        "model": label, "train_aicc": aicc_value,
                        "sigmoid_level_doy": fit["params"][0],
                        "sigmoid_amplitude_days": fit["params"][1],
                        "sigmoid_steepness_per_decade": fit["params"][2],
                        "sigmoid_center_year": fit["start_year"] + 10 * fit["params"][3],
                        "temp_anomaly_slope_days_per_c": fit["params"][4] if temp_adjusted else np.nan,
                        "temp_trend_c_per_year": temp_trend if temp_adjusted else np.nan,
                        **metrics(yte, model_preds[label]),
                    })

                for label, temp_adjusted in [("two_phase_sigmoid", False),
                                              ("two_phase_plus_temp_anomaly", True)]:
                    fit = fit_two_phase(tr_year, ytr, atr if temp_adjusted else None)
                    if fit is None:
                        continue
                    model_preds[label] = predict_two(
                        fit, te_year, ate if temp_adjusted else None,
                        origin_year=float(tr_year.min()),
                    )
                    rows.append({
                        "station": station, "stage": stage, "assigned_target_taxon": taxon,
                        "cutoff_year": cutoff, "test_start_year": test_start,
                        "test_end_year": test_end, "n_train": len(train), "n_test": len(test),
                        "model": label, "train_aicc": fit["train_aicc"],
                        "transition_midpoint_year": fit["midpoint"],
                        "transition_scale_years": fit["scale"],
                        "transition_10_90_years": 4.394449 * fit["scale"],
                        "phase1_level_doy": fit["params"][0],
                        "phase1_amplitude_days": fit["params"][1],
                        "phase1_steepness_per_decade": fit["params"][2],
                        "phase1_center_year": float(tr_year.min()) + 10 * fit["params"][3],
                        "phase2_level_doy": fit["params"][4],
                        "phase2_amplitude_days": fit["params"][5],
                        "phase2_steepness_per_decade": fit["params"][6],
                        "phase2_center_year": float(tr_year.min()) + 10 * fit["params"][7],
                        "temp_anomaly_slope_days_per_c": fit["params"][8] if temp_adjusted else np.nan,
                        "temp_trend_c_per_year": temp_trend if temp_adjusted else np.nan,
                        **metrics(yte, model_preds[label]),
                    })

                for model, predicted in model_preds.items():
                    for yr, observed, pred in zip(te_year, yte, predicted):
                        prediction_rows.append({
                            "station": station, "stage": stage, "assigned_target_taxon": taxon,
                            "cutoff_year": cutoff, "model": model, "year": int(yr),
                            "observed_doy": observed, "predicted_doy": pred,
                            "error_days": observed - pred,
                        })

    scores = pd.DataFrame(rows)
    predictions = pd.DataFrame(prediction_rows)
    scores.to_csv(SCORE_OUT, index=False, float_format="%.6f")
    predictions.to_csv(PRED_OUT, index=False, float_format="%.6f")
    print(f"Scored {len(scores)} station-stage-fold-model combinations")
    print("Median held-out RMSE / predictive R2 by cutoff and model:")
    print(scores.groupby(["cutoff_year", "model"])[
        ["test_rmse_days", "test_predictive_r2"]
    ].median().round(3).to_string())
    print(f"Saved {SCORE_OUT.relative_to(ROOT)} and {PRED_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
