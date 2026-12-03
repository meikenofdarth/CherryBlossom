"""Species-stratified LOSO test of smooth phase changes in bloom response.

Compares the existing pooled temperature+latitude baseline, a constant
temperature+latitude+year model, and a smooth ramp that changes bloom level,
year trend, and temperature sensitivity. Transition tuning is nested by
station within the outer training species group. This is an empirical model,
not the CO2 dynamical system or a tipping-point test.
"""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCORE_OUT = DATA / "loso_species_phase_ramp_scores.csv"
PRED_OUT = DATA / "loso_species_phase_ramp_predictions.csv"
MIN_OUTER_TRAIN_SITES = 2
MIN_TEST_RECORDS = 8
SCALES = [3.0, 8.0, 15.0]
MIDPOINT_QUANTILES = [0.35, 0.50, 0.65]


def feature_matrix(frame, model, centers, tau=None, scale=None):
    year_center, temp_center, lat_center = centers
    year = frame["Year"].to_numpy(float)
    temp = frame["Feb_Mar_Temp"].to_numpy(float)
    lat = frame["Latitude"].to_numpy(float)
    t = (year - year_center) / 10.0
    tc = temp - temp_center
    lc = lat - lat_center
    columns = [np.ones(len(frame)), tc, lc]
    if model in {"linear_temp_lat_year", "phase_ramp"}:
        columns.append(t)
    if model == "phase_ramp":
        ramp = expit((year - tau) / scale)
        columns.extend([ramp, ramp * t, ramp * tc])
    return np.column_stack(columns)


def fit_model(train, stage_col, model, tau=None, scale=None):
    centers = (
        float(train.Year.mean()),
        float(train.Feb_Mar_Temp.mean()),
        float(train.Latitude.mean()),
    )
    X = feature_matrix(train, model, centers, tau, scale)
    y = train[stage_col].to_numpy(float)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    residual = y - X @ beta
    return {"centers": centers, "beta": beta, "train_rmse": float(np.sqrt(np.mean(residual**2)))}


def predict_model(fit, frame, stage_col, model, tau=None, scale=None):
    X = feature_matrix(frame, model, fit["centers"], tau, scale)
    return X @ fit["beta"]


def score_test(actual, predicted):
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


def transition_candidates(train):
    years = train.Year.to_numpy(float)
    unique_years = np.unique(years)
    candidates = []
    for q, scale in product(MIDPOINT_QUANTILES, SCALES):
        tau = float(np.quantile(unique_years, q))
        if tau <= unique_years.min() or tau >= unique_years.max():
            continue
        candidate = (tau, scale)
        if candidate not in candidates:
            candidates.append(candidate)
    return candidates


def select_transition_nested(train, stage_col):
    """Select transition midpoint/scale by inner leave-one-station-out RMSE."""
    candidates = transition_candidates(train)
    sites = sorted(train["Site Name"].unique())
    scored = []
    for tau, scale in candidates:
        station_errors = []
        for site in sites:
            inner_train = train.loc[train["Site Name"].ne(site)]
            inner_test = train.loc[train["Site Name"].eq(site)]
            if inner_train["Site Name"].nunique() < MIN_OUTER_TRAIN_SITES or len(inner_test) < MIN_TEST_RECORDS:
                continue
            fit = fit_model(inner_train, stage_col, "phase_ramp", tau, scale)
            prediction = predict_model(fit, inner_test, stage_col, "phase_ramp", tau, scale)
            station_errors.append(np.sqrt(np.mean(np.square(inner_test[stage_col].to_numpy(float) - prediction))))
        if station_errors:
            scored.append((float(np.mean(station_errors)), tau, scale, len(station_errors)))
    if not scored:
        return None
    # Deterministic tie-break: smaller scale, then earlier midpoint.
    rmse, tau, scale, n_inner = min(scored, key=lambda row: (row[0], row[2], row[1]))
    return {"tau": tau, "scale": scale, "inner_mean_station_rmse": rmse,
            "n_inner_stations": n_inner}


def main():
    weather = pd.read_csv(DATA / "station_year_weather_jma.csv")
    species = pd.read_csv(DATA / "station_year_species_audit.csv")
    data = weather.merge(
        species[["Site Name", "Year", "First_Bloom_Assigned_Target_Taxon",
                 "Full_Bloom_Assigned_Target_Taxon"]],
        on=["Site Name", "Year"], how="left", validate="one_to_one",
    )
    if data[["First_Bloom_Assigned_Target_Taxon", "Full_Bloom_Assigned_Target_Taxon"]].isna().any().any():
        raise ValueError("Weather station-years need official annual target-taxon labels")
    stage_specs = [
        ("First bloom", "First_DOY", "First_Bloom_Assigned_Target_Taxon"),
        ("Full bloom", "Full_DOY", "Full_Bloom_Assigned_Target_Taxon"),
    ]
    score_rows, prediction_rows = [], []
    models = ["pooled_temp_lat", "linear_temp_lat_year", "phase_ramp"]

    for stage, stage_col, taxon_col in stage_specs:
        stage_data = data.dropna(subset=[stage_col, "Feb_Mar_Temp", "Latitude", "Year"])
        for taxon, taxon_data in stage_data.groupby(taxon_col):
            taxon_data = taxon_data.copy()
            taxon_data["Year"] = taxon_data["Year"].astype(int)
            sites = sorted(taxon_data["Site Name"].unique())
            for heldout in sites:
                train = taxon_data.loc[taxon_data["Site Name"].ne(heldout)].copy()
                test = taxon_data.loc[taxon_data["Site Name"].eq(heldout)].copy()
                if train["Site Name"].nunique() < MIN_OUTER_TRAIN_SITES or len(test) < MIN_TEST_RECORDS:
                    continue
                transition = select_transition_nested(train, stage_col)
                if transition is None:
                    continue
                for model in models:
                    tau = transition["tau"] if model == "phase_ramp" else None
                    scale = transition["scale"] if model == "phase_ramp" else None
                    fit = fit_model(train, stage_col, model, tau, scale)
                    prediction = predict_model(fit, test, stage_col, model, tau, scale)
                    result = {
                        "bloom_stage": stage,
                        "assigned_target_taxon": taxon,
                        "heldout_station": heldout,
                        "model": model,
                        "n_train_stations": train["Site Name"].nunique(),
                        "n_train_station_years": len(train),
                        "n_test": len(test),
                        "test_first_year": int(test.Year.min()),
                        "test_last_year": int(test.Year.max()),
                        "selected_transition_midpoint_year": tau if model == "phase_ramp" else np.nan,
                        "selected_transition_scale_years": scale if model == "phase_ramp" else np.nan,
                        "selected_transition_10_90_years": 4.394449 * scale if model == "phase_ramp" else np.nan,
                        "inner_mean_station_rmse_days": transition["inner_mean_station_rmse"] if model == "phase_ramp" else np.nan,
                        "n_inner_stations": transition["n_inner_stations"] if model == "phase_ramp" else np.nan,
                        "train_rmse_days": fit["train_rmse"],
                        **score_test(test[stage_col], prediction),
                    }
                    score_rows.append(result)
                    for (_, obs), pred in zip(test.iterrows(), prediction):
                        prediction_rows.append({
                            **{k: result[k] for k in ["bloom_stage", "assigned_target_taxon",
                                "heldout_station", "model", "selected_transition_midpoint_year",
                                "selected_transition_scale_years"]},
                            "year": int(obs.Year),
                            "observed_doy": float(obs[stage_col]),
                            "predicted_doy": float(pred),
                            "error_days": float(obs[stage_col] - pred),
                        })

    scores = pd.DataFrame(score_rows)
    predictions = pd.DataFrame(prediction_rows)
    scores.to_csv(SCORE_OUT, index=False, float_format="%.6f")
    predictions.to_csv(PRED_OUT, index=False, float_format="%.6f")
    print(f"LOSO station-stage-taxon folds: {scores.groupby(['bloom_stage','model']).size().max()}")
    print("Median held-out RMSE / predictive R2 by stage and model:")
    print(scores.groupby(["bloom_stage", "model"])[["test_rmse_days", "test_predictive_r2"]]
          .median().round(3).to_string())
    print("\nPer-taxon summary:")
    print(scores.groupby(["assigned_target_taxon", "bloom_stage", "model"])[
        ["test_rmse_days", "test_predictive_r2"]].median().round(3).to_string())
    print(f"Saved {SCORE_OUT.relative_to(ROOT)} and {PRED_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
