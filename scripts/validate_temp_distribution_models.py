"""Out-of-sample comparison: do temperature-distribution features improve
on the mean-temperature baseline for bloom-date prediction?

This is the key validation test for suggestions.txt §4–5.  The exploratory
partial-correlation screen found associations between distribution features
and bloom timing after controlling for station, year, and mean temperature.
This script tests whether those associations translate to held-out predictive
improvement.

Design:
    Baseline:   bloom_DOY ~ feb_mar_temp   (station-specific, chronological)
                bloom_DOY ~ feb_mar_temp + latitude  (LOSO, pooled)

    Candidates: baseline + ONE prespecified distribution feature
                baseline + ALL prespecified distribution features (grouped)

    Features are prespecified from the exploratory screen (top candidates):
        - pre_bloom_T_std          (temperature variability)
        - pre_bloom_dT_mean        (day-to-day temperature change)
        - pre_bloom_DTR_mean       (diurnal temperature range)
        - pre_bloom_humidity_mean  (humidity, Open-Meteo)
        - pre_bloom_sunshine_mean  (sunshine hours)

    All features use the 1954–1990 climatological pre-bloom window, so
    the window definition does not depend on held-out data.

Validation:
    1. Chronological holdout (train ≤ 2005, test 2006–2024)
       Station-specific models.
    2. Leave-one-station-out (LOSO)
       Pooled model with latitude.
    3. Bootstrap uncertainty (station-level block bootstrap)

Note: candidate features were nominated after exploratory screening of the
full record, so results are holdout comparisons, not an untouched confirmatory
test. Interpret chronological results as exploratory.

Protocol: the chronological cutoff matches the final fold of the existing
daily thermal baseline (train through 2005, test 2006--2024), with the same
95% seasonal coverage threshold. Eligibility and minimum sample counts differ
slightly, so paired summaries explicitly restrict each candidate to common
station-years with the baseline.

Run:
    python3 scripts/validate_temp_distribution_models.py

Outputs:
    data/temp_dist_model_scores.csv      — RMSE/MAE by model, stage, fold
    data/temp_dist_model_predictions.csv — held-out predictions
    data/temp_dist_model_summary.csv     — summary comparison with bootstrap CI
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
FEATURES_FILE = ROOT / "data/temp_distribution_features.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
STATIONS_FILE = ROOT / "data/jma_daily_station_ids.csv"

OUT_SCORES = ROOT / "data/temp_dist_model_scores.csv"
OUT_PREDICTIONS = ROOT / "data/temp_dist_model_predictions.csv"
OUT_SUMMARY = ROOT / "data/temp_dist_model_summary.csv"

MIN_COVERAGE = 0.95

# Prespecified candidate features (from exploratory screen)
SINGLE_FEATURES = [
    "pre_bloom_T_std",
    "pre_bloom_dT_mean",
    "pre_bloom_DTR_mean",
    "pre_bloom_humidity_mean",
    "pre_bloom_sunshine_mean",
    "pre_bloom_n_above_15",
    "pre_bloom_max_warm_spell",
]

# Features available for all 20 stations (JMA-only)
JMA_FEATURES = [
    "pre_bloom_T_std",
    "pre_bloom_dT_mean",
    "pre_bloom_n_above_15",
    "pre_bloom_max_warm_spell",
]

# Features requiring Open-Meteo multivar (18 stations)
MULTIVAR_FEATURES = [
    "pre_bloom_DTR_mean",
    "pre_bloom_humidity_mean",
    "pre_bloom_sunshine_mean",
]

N_BOOTSTRAP = 1000
CUTOFF_YEAR = 2005


def rmse(actual, predicted):
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mae(actual, predicted):
    return float(np.mean(np.abs(actual - predicted)))


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------
def prepare_data():
    """Build a merged table of phenology + Feb-Mar temperature + features."""
    print("Loading data...", flush=True)

    # Daily temperatures for Feb-Mar mean
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date", "Temp"])

    stations = pd.read_csv(STATIONS_FILE)["Site Name"].tolist()

    # Compute Feb-Mar mean and season coverage per station-year
    weather_records = []
    for site, sdf in daily.groupby("Site Name"):
        if site not in stations:
            continue
        sdf = sdf.set_index("Date")["Temp"]
        for year in range(1954, 2025):
            start = pd.Timestamp(year=year - 1, month=11, day=1)
            end = pd.Timestamp(year=year, month=5, day=31)
            season = pd.date_range(start, end, freq="D")
            temps = sdf.reindex(season).to_numpy(dtype=float)
            coverage = float(np.isfinite(temps).mean())
            if coverage < MIN_COVERAGE:
                continue
            feb_mar = (season.year == year) & np.isin(season.month, [2, 3])
            feb_mar_temp = float(np.nanmean(temps[feb_mar]))
            if not np.isfinite(feb_mar_temp):
                continue
            weather_records.append({
                "Site Name": site,
                "Season_Year": year,
                "feb_mar_temp": feb_mar_temp,
                "coverage": coverage,
            })

    weather = pd.DataFrame(weather_records)

    # Phenology
    pheno = pd.read_csv(PHENOLOGY)
    pheno = pheno[pheno["Site Name"].isin(stations)]
    pheno = pheno.rename(columns={"Year": "Season_Year"})
    pheno = pheno[["Site Name", "Season_Year", "First_DOY", "Full_DOY",
                    "Latitude", "Main_Analysis_Eligible"]].copy()

    # Distribution features
    features = pd.read_csv(FEATURES_FILE)
    feat_cols = ["Site Name", "Season_Year"] + [
        f for f in SINGLE_FEATURES if f in features.columns
    ]
    features = features[feat_cols]

    # Merge everything
    data = weather.merge(pheno, on=["Site Name", "Season_Year"], how="inner")
    data = data.merge(features, on=["Site Name", "Season_Year"], how="left")
    data = data[data["Main_Analysis_Eligible"].fillna(False).astype(bool)]

    print(f"  Merged dataset: {len(data)} station-years, "
          f"{data['Site Name'].nunique()} stations")
    print(f"  Years: {data['Season_Year'].min()}-{data['Season_Year'].max()}")

    return data


# ---------------------------------------------------------------------------
# Model definitions
# ---------------------------------------------------------------------------
def fit_linear(X_train, y_train, X_test):
    """OLS fit and predict."""
    beta = np.linalg.lstsq(X_train, y_train, rcond=None)[0]
    return X_test @ beta, beta


def build_design_matrix(df, feature_cols, include_latitude=False):
    """Build design matrix: intercept + feb_mar_temp + optional features."""
    cols = [np.ones(len(df)), df["feb_mar_temp"].values]
    if include_latitude:
        cols.append(df["Latitude"].values)
    for fc in feature_cols:
        if fc in df.columns:
            cols.append(df[fc].values)
    return np.column_stack(cols)


# ---------------------------------------------------------------------------
# Model configurations
# ---------------------------------------------------------------------------
def get_model_configs():
    """Return list of (model_name, feature_cols, requires_multivar) tuples."""
    configs = [
        ("Baseline: Feb-Mar temp", [], False),
    ]

    # Single-feature augmentations
    for feat in SINGLE_FEATURES:
        is_mv = feat in MULTIVAR_FEATURES
        configs.append((f"+ {feat}", [feat], is_mv))

    # Grouped: all JMA-only features
    configs.append((
        "Group: JMA distribution features",
        JMA_FEATURES,
        False,
    ))

    # Grouped: all features (requires multivar)
    configs.append((
        "Group: all distribution features",
        SINGLE_FEATURES,
        True,
    ))

    return configs


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def run_chronological(data):
    """Station-specific chronological validation (train ≤ 2005, test 2006-2024)."""
    print("\n--- Chronological Validation ---", flush=True)
    configs = get_model_configs()
    all_scores = []
    all_preds = []

    for stage, doy_col in [("first", "First_DOY"), ("full", "Full_DOY")]:
        for model_name, feat_cols, requires_mv in configs:
            station_rmses = []

            for station in sorted(data["Site Name"].unique()):
                sdf = data[(data["Site Name"] == station) &
                           data[doy_col].notna()].copy()

                # Check feature availability
                if feat_cols:
                    avail = all(f in sdf.columns and sdf[f].notna().sum() > 10
                               for f in feat_cols)
                    if not avail:
                        continue
                    sdf = sdf.dropna(subset=feat_cols)

                train = sdf[sdf["Season_Year"] <= CUTOFF_YEAR]
                test = sdf[sdf["Season_Year"] > CUTOFF_YEAR]

                if len(train) < 15 or len(test) < 5:
                    continue

                X_train = build_design_matrix(train, feat_cols)
                X_test = build_design_matrix(test, feat_cols)
                y_train = train[doy_col].values

                try:
                    pred, beta = fit_linear(X_train, y_train, X_test)
                except np.linalg.LinAlgError:
                    continue

                actual = test[doy_col].values
                errors = pred - actual
                r = rmse(actual, pred)
                station_rmses.append(r)

                for i, (_, row) in enumerate(test.iterrows()):
                    all_preds.append({
                        "validation": "chronological",
                        "model": model_name,
                        "stage": stage,
                        "Site Name": station,
                        "Season_Year": int(row["Season_Year"]),
                        "actual_doy": float(actual[i]),
                        "predicted_doy": float(pred[i]),
                        "error": float(errors[i]),
                    })

            if station_rmses:
                med_rmse = float(np.median(station_rmses))
                pooled_rmse = rmse(
                    np.array([p["actual_doy"] for p in all_preds
                              if p["model"] == model_name
                              and p["stage"] == stage
                              and p["validation"] == "chronological"]),
                    np.array([p["predicted_doy"] for p in all_preds
                              if p["model"] == model_name
                              and p["stage"] == stage
                              and p["validation"] == "chronological"])
                )
                n_sta = len(station_rmses)
                all_scores.append({
                    "validation": "chronological",
                    "model": model_name,
                    "stage": stage,
                    "median_station_rmse": med_rmse,
                    "pooled_rmse": pooled_rmse,
                    "n_stations": n_sta,
                    "n_predictions": sum(1 for p in all_preds
                                         if p["model"] == model_name
                                         and p["stage"] == stage
                                         and p["validation"] == "chronological"),
                })
                print(f"  {model_name:45s} {stage:5s}  "
                      f"med={med_rmse:.2f}  pool={pooled_rmse:.2f}  "
                      f"sta={n_sta}")

    return all_scores, all_preds


def run_loso(data):
    """Leave-one-station-out validation with pooled models."""
    print("\n--- Leave-One-Station-Out Validation ---", flush=True)
    configs = get_model_configs()
    all_scores = []
    all_preds = []

    for stage, doy_col in [("first", "First_DOY"), ("full", "Full_DOY")]:
        for model_name, feat_cols, requires_mv in configs:
            station_rmses = []
            stations = sorted(data["Site Name"].unique())

            for held_out in stations:
                # Training data: all other stations
                train_mask = (data["Site Name"] != held_out) & data[doy_col].notna()
                test_mask = (data["Site Name"] == held_out) & data[doy_col].notna()

                if feat_cols:
                    for f in feat_cols:
                        if f in data.columns:
                            train_mask = train_mask & data[f].notna()
                            test_mask = test_mask & data[f].notna()

                train = data[train_mask]
                test = data[test_mask]

                if len(train) < 40 or len(test) < 5:
                    continue

                # LOSO uses latitude as a predictor for spatial transfer
                X_train = build_design_matrix(train, feat_cols,
                                              include_latitude=True)
                X_test = build_design_matrix(test, feat_cols,
                                             include_latitude=True)
                y_train = train[doy_col].values

                try:
                    pred, beta = fit_linear(X_train, y_train, X_test)
                except np.linalg.LinAlgError:
                    continue

                actual = test[doy_col].values
                errors = pred - actual
                r = rmse(actual, pred)
                station_rmses.append(r)

                for i, (_, row) in enumerate(test.iterrows()):
                    all_preds.append({
                        "validation": "loso",
                        "model": model_name,
                        "stage": stage,
                        "Site Name": held_out,
                        "Season_Year": int(row["Season_Year"]),
                        "actual_doy": float(actual[i]),
                        "predicted_doy": float(pred[i]),
                        "error": float(errors[i]),
                    })

            if station_rmses:
                med_rmse = float(np.median(station_rmses))
                pooled_rmse = rmse(
                    np.array([p["actual_doy"] for p in all_preds
                              if p["model"] == model_name
                              and p["stage"] == stage
                              and p["validation"] == "loso"]),
                    np.array([p["predicted_doy"] for p in all_preds
                              if p["model"] == model_name
                              and p["stage"] == stage
                              and p["validation"] == "loso"])
                )
                n_sta = len(station_rmses)
                all_scores.append({
                    "validation": "loso",
                    "model": model_name,
                    "stage": stage,
                    "median_station_rmse": med_rmse,
                    "pooled_rmse": pooled_rmse,
                    "n_stations": n_sta,
                    "n_predictions": sum(1 for p in all_preds
                                         if p["model"] == model_name
                                         and p["stage"] == stage
                                         and p["validation"] == "loso"),
                })
                print(f"  {model_name:45s} {stage:5s}  "
                      f"med={med_rmse:.2f}  pool={pooled_rmse:.2f}  "
                      f"sta={n_sta}")

    return all_scores, all_preds


def bootstrap_summary(all_preds_df, n_boot=N_BOOTSTRAP):
    """Station-level block bootstrap for RMSE difference confidence intervals."""
    print("\n--- Bootstrap Uncertainty ---", flush=True)
    rng = np.random.default_rng(42)

    results = []
    baseline_name = "Baseline: Feb-Mar temp"

    for validation in ["chronological", "loso"]:
        for stage in ["first", "full"]:
            pdf = all_preds_df[
                (all_preds_df["validation"] == validation) &
                (all_preds_df["stage"] == stage)
            ]
            if len(pdf) == 0:
                continue

            models = [m for m in pdf["model"].unique() if m != baseline_name]
            base_preds = pdf[pdf["model"] == baseline_name].set_index(
                ["Site Name", "Season_Year"])

            for model in models:
                mod_preds = pdf[pdf["model"] == model].set_index(
                    ["Site Name", "Season_Year"])

                # Find common station-years
                common_idx = base_preds.index.intersection(mod_preds.index)
                if len(common_idx) < 20:
                    continue

                base = base_preds.loc[common_idx]
                mod = mod_preds.loc[common_idx]

                base_sq = (base["actual_doy"] - base["predicted_doy"]).values ** 2
                mod_sq = (mod["actual_doy"] - mod["predicted_doy"]).values ** 2

                # Station-level block bootstrap. Cache each station's matched
                # squared errors as arrays; avoid repeated pandas alignment in
                # the bootstrap loop.
                station_values = base.index.get_level_values("Site Name").to_numpy()
                stations = pd.unique(station_values)
                base_by_station = {
                    s: base_sq[station_values == s] for s in stations
                }
                mod_by_station = {
                    s: mod_sq[station_values == s] for s in stations
                }
                diffs = []
                for _ in range(n_boot):
                    boot_stations = rng.choice(stations, size=len(stations),
                                               replace=True)
                    boot_base_sq = np.concatenate(
                        [base_by_station[s] for s in boot_stations]
                    )
                    boot_mod_sq = np.concatenate(
                        [mod_by_station[s] for s in boot_stations]
                    )
                    if len(boot_base_sq) == 0:
                        continue
                    d = np.sqrt(np.mean(boot_mod_sq)) - np.sqrt(np.mean(boot_base_sq))
                    diffs.append(d)

                diffs = np.array(diffs)
                results.append({
                    "validation": validation,
                    "stage": stage,
                    "model": model,
                    "n_common": len(common_idx),
                    "baseline_rmse": float(np.sqrt(np.mean(base_sq))),
                    "model_rmse": float(np.sqrt(np.mean(mod_sq))),
                    "rmse_diff_median": float(np.median(diffs)),
                    "rmse_diff_2.5": float(np.percentile(diffs, 2.5)),
                    "rmse_diff_97.5": float(np.percentile(diffs, 97.5)),
                    "pct_better": float(np.mean(diffs < 0) * 100),
                })
                ci_lo = np.percentile(diffs, 2.5)
                ci_hi = np.percentile(diffs, 97.5)
                sig = "**" if ci_hi < 0 or ci_lo > 0 else ""
                print(f"  {validation:15s} {stage:5s} {model:45s}  "
                      f"Δ={np.median(diffs):+.2f} "
                      f"[{ci_lo:+.2f}, {ci_hi:+.2f}] {sig}")

    return pd.DataFrame(results)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print("=" * 70)
    print("EXPLORATORY HOLDOUT: TEMPERATURE DISTRIBUTION FEATURES")
    print("=" * 70)

    data = prepare_data()

    chrono_scores, chrono_preds = run_chronological(data)
    loso_scores, loso_preds = run_loso(data)

    # Combine scores
    all_scores = pd.DataFrame(chrono_scores + loso_scores)
    all_scores.to_csv(OUT_SCORES, index=False)

    all_preds = pd.DataFrame(chrono_preds + loso_preds)
    all_preds.to_csv(OUT_PREDICTIONS, index=False)

    # Bootstrap summary
    summary = bootstrap_summary(all_preds)
    summary.to_csv(OUT_SUMMARY, index=False)

    print(f"\n{'=' * 70}")
    print(f"Saved {len(all_scores)} scores to {OUT_SCORES.name}")
    print(f"Saved {len(all_preds)} predictions to {OUT_PREDICTIONS.name}")
    print(f"Saved {len(summary)} bootstrap summaries to {OUT_SUMMARY.name}")
    print(f"{'=' * 70}")

    # Final summary table
    print("\n--- CHRONOLOGICAL (median station RMSE, days) ---")
    chrono = all_scores[all_scores["validation"] == "chronological"]
    if len(chrono):
        pvt = chrono.pivot_table(values="median_station_rmse",
                                  index="model", columns="stage")
        print(pvt.round(2).to_string())

    print("\n--- LOSO (median station RMSE, days) ---")
    loso = all_scores[all_scores["validation"] == "loso"]
    if len(loso):
        pvt = loso.pivot_table(values="median_station_rmse",
                                index="model", columns="stage")
        print(pvt.round(2).to_string())

    print("\n--- Bootstrap intervals (negative = improvement over baseline) ---")
    if len(summary):
        for _, row in summary.iterrows():
            print(f"  {row['validation']:15s} {row['stage']:5s} "
                  f"{row['model']:45s}  "
                  f"Δ={row['rmse_diff_median']:+.2f} "
                  f"[{row['rmse_diff_2.5']:+.2f}, "
                  f"{row['rmse_diff_97.5']:+.2f}]  "
                  f"({row['pct_better']:.0f}% better)")


if __name__ == "__main__":
    main()
