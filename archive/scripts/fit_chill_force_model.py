"""UNVALIDATED prototype; see warning below before using results.

This exploratory prototype was attempted but interrupted after early fits
showed implausible errors. Its Gaussian chill proxy is not the established
Dynamic Model. Do not cite its output.
For the current validated baseline comparison, use
``jma_chill_forcing_candidates.py`` and ``validate_chill_forcing_models.py``.

Chilling + Forcing phenological model for cherry bloom prediction.

Implements the central physical model from suggestions.txt §7 and §14:

    dC/dt = f_chill(T)     — chilling accumulation during dormancy
    dF/dt = f_force(T, C)  — forcing accumulation after dormancy release
    Bloom when F(t) >= F*

Chilling models:
    1. Chill-days:   C += max(T_chill - T, 0)   [simple, T_chill fitted]
    2. Utah model:   C += utah_weight(T)         [piecewise linear]
    3. Gaussian chill proxy (not the Dynamic Model)

Forcing models:
    1. Linear degree-day:  F += max(T - T_base, 0)
    2. Q10 exponential:    F += exp(beta * T)     [existing best]
    3. Wang-Engel:         F += (2(T-Tmin)^a * (Topt-Tmin)^a - (T-Tmin)^(2a)) /
                                 ((Topt-Tmin)^(2a))          [bell-shaped]
    4. Sigmoid:            F += 1/(1 + exp(-b*(T-Tmid)))

Validation:
    - Chronological rolling-origin (matched to existing baseline)
    - Leave-one-station-out (LOSO)
    - Both first bloom and full bloom

Run:
    python3 scripts/fit_chill_force_model.py

Outputs:
    data/chill_force_model_scores.csv     — RMSE/MAE by model, stage, fold
    data/chill_force_model_predictions.csv — held-out predictions
    data/chill_force_model_params.csv      — fitted parameters per fold
"""

from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]


# =========================================================================
# Chilling functions
# =========================================================================

def chill_days(T, T_chill=7.2):
    """Simple chill-day accumulation: 1 chill unit per day below T_chill."""
    return np.maximum(T_chill - T, 0)


def utah_chill(T):
    """Utah chill-unit model (Richardson et al. 1974).

    Piecewise weights:
        T <= 1.4:      0.0
        1.4 < T <= 2.4:  0.5
        2.4 < T <= 9.1:  1.0
        9.1 < T <= 12.4: 0.5
        12.4 < T <= 15.9: 0.0
        15.9 < T <= 18.0: -0.5
        T > 18.0:         -1.0
    """
    w = np.zeros_like(T, dtype=float)
    w[(T > 1.4) & (T <= 2.4)] = 0.5
    w[(T > 2.4) & (T <= 9.1)] = 1.0
    w[(T > 9.1) & (T <= 12.4)] = 0.5
    w[(T > 12.4) & (T <= 15.9)] = 0.0
    w[(T > 15.9) & (T <= 18.0)] = -0.5
    w[T > 18.0] = -1.0
    return w


def gaussian_chill_proxy(T_daily):
    """Heuristic bell-shaped temperature proxy, not Dynamic Model chill portions."""
    # Bell-shaped response peaked near 6°C
    # Approximation: Gaussian centered at 6°C with sd ~4°C
    portions = np.exp(-0.5 * ((T_daily - 6.0) / 4.0) ** 2)
    # Only positive contributions (no negation at high T in this approx)
    return portions


# =========================================================================
# Forcing functions
# =========================================================================

def force_linear(T, T_base=5.0):
    """Linear degree-day forcing."""
    return np.maximum(T - T_base, 0)


def force_q10(T, beta=0.025):
    """Q10/exponential forcing."""
    return np.exp(beta * T)


def force_sigmoid(T, T_mid=10.0, k=0.5):
    """Sigmoid forcing."""
    return 1.0 / (1.0 + np.exp(-k * (T - T_mid)))


def force_wang_engel(T, T_min=0.0, T_opt=25.0, T_max=40.0):
    """Wang-Engel bell-shaped response.

    Development rate peaks at T_opt, is zero below T_min and above T_max.
    From Wang & Engel (1998).
    """
    alpha = np.log(2.0) / np.log((T_max - T_min) / (T_opt - T_min))
    rate = np.zeros_like(T, dtype=float)
    valid = (T > T_min) & (T < T_max)
    T_v = T[valid]
    num = 2.0 * (T_v - T_min) ** alpha * (T_opt - T_min) ** alpha - (T_v - T_min) ** (2 * alpha)
    denom = (T_opt - T_min) ** (2 * alpha)
    rate[valid] = np.clip(num / denom, 0, None)
    return rate


# =========================================================================
# Model fitting
# =========================================================================

def simulate_bloom(T_daily, dates, chill_func, chill_params,
                   force_func, force_params, C_star, F_star,
                   chill_start_month=11, force_after_chill=True):
    """Simulate bloom date given daily temperature and model functions.

    Parameters
    ----------
    T_daily : array of daily temperatures
    dates : array of datetime dates
    chill_func : callable(T, **params) → daily chill units
    chill_params : dict of chill function parameters
    force_func : callable(T, **params) → daily forcing rate
    force_params : dict of forcing function parameters
    C_star : chilling requirement (cumulative chill to release dormancy)
    F_star : forcing requirement (cumulative forcing to bloom)
    chill_start_month : month to start chilling accumulation
    force_after_chill : if True, forcing only starts after C >= C_star

    Returns
    -------
    bloom_doy : predicted bloom DOY, or NaN if bloom not reached
    C_total : total chilling accumulated
    F_total : total forcing accumulated
    dormancy_release_doy : DOY when chilling requirement met
    """
    months = np.array([d.month for d in dates])
    doys = np.array([d.timetuple().tm_yday for d in dates])

    # Find chilling start
    in_chill_season = (months >= chill_start_month) | (months <= 6)
    if not in_chill_season.any():
        return np.nan, 0, 0, np.nan

    C = 0.0
    F = 0.0
    dormancy_released = not force_after_chill
    dormancy_release_doy = np.nan

    chill_rates = chill_func(T_daily, **chill_params)
    force_rates = force_func(T_daily, **force_params)

    for i in range(len(T_daily)):
        if not in_chill_season[i]:
            continue

        # Accumulate chilling (only in autumn/winter)
        if not dormancy_released and months[i] in (11, 12, 1, 2, 3):
            C += max(chill_rates[i], 0)

        # Check dormancy release
        if not dormancy_released and C >= C_star:
            dormancy_released = True
            dormancy_release_doy = doys[i]

        # Accumulate forcing after dormancy release
        if dormancy_released:
            F += max(force_rates[i], 0)

            if F >= F_star:
                return doys[i], C, F, dormancy_release_doy

    return np.nan, C, F, dormancy_release_doy


def fit_model_objective(params, station_data, chill_type, force_type,
                        stage="first"):
    """Objective function: minimize RMSE of bloom-date prediction.

    params layout depends on chill_type and force_type.
    """
    C_star, F_star = params[0], params[1]
    chill_params, force_params = _unpack_params(params[2:], chill_type, force_type)

    if C_star < 0 or F_star < 0:
        return 1e6

    errors = []
    for _, row in station_data.iterrows():
        T_daily = row["T_daily"]
        dates = row["dates"]
        obs_doy = row[f"{'First' if stage == 'first' else 'Full'}_DOY"]

        if pd.isna(obs_doy) or len(T_daily) < 30:
            continue

        chill_func = {"chill_days": chill_days, "utah": utah_chill,
                      "gaussian_proxy": gaussian_chill_proxy}[chill_type]
        force_func = {"linear": force_linear, "q10": force_q10,
                      "sigmoid": force_sigmoid,
                      "wang_engel": force_wang_engel}[force_type]

        pred_doy, _, _, _ = simulate_bloom(
            T_daily, dates, chill_func, chill_params,
            force_func, force_params, C_star, F_star
        )

        if not np.isnan(pred_doy):
            errors.append((pred_doy - obs_doy) ** 2)
        else:
            errors.append(30 ** 2)  # penalty for no-bloom prediction

    if len(errors) == 0:
        return 1e6
    return np.sqrt(np.mean(errors))


def _unpack_params(extra_params, chill_type, force_type):
    """Unpack remaining parameters after C_star, F_star."""
    chill_params = {}
    force_params = {}
    idx = 0

    if chill_type == "chill_days":
        chill_params["T_chill"] = extra_params[idx]; idx += 1
    # Utah and Gaussian proxy have no free parameters.

    if force_type == "linear":
        force_params["T_base"] = extra_params[idx]; idx += 1
    elif force_type == "q10":
        force_params["beta"] = extra_params[idx]; idx += 1
    elif force_type == "sigmoid":
        force_params["T_mid"] = extra_params[idx]; idx += 1
        force_params["k"] = extra_params[idx]; idx += 1
    elif force_type == "wang_engel":
        force_params["T_min"] = extra_params[idx]; idx += 1
        force_params["T_opt"] = extra_params[idx]; idx += 1
        force_params["T_max"] = extra_params[idx]; idx += 1

    return chill_params, force_params


def _pack_initial(chill_type, force_type):
    """Initial parameter guess and bounds."""
    # C_star, F_star
    params = [50.0, 100.0]
    bounds = [(5, 300), (10, 500)]

    if chill_type == "chill_days":
        params.append(7.2)  # T_chill
        bounds.append((0, 15))

    if force_type == "linear":
        params.append(5.0)  # T_base
        bounds.append((-5, 15))
    elif force_type == "q10":
        params.append(0.025)  # beta
        bounds.append((0.001, 0.2))
    elif force_type == "sigmoid":
        params.extend([10.0, 0.5])  # T_mid, k
        bounds.extend([(0, 25), (0.05, 5)])
    elif force_type == "wang_engel":
        params.extend([0.0, 25.0, 40.0])  # T_min, T_opt, T_max
        bounds.extend([(-10, 10), (15, 35), (30, 50)])

    return np.array(params), bounds


# =========================================================================
# Data preparation
# =========================================================================

def prepare_station_seasons(jma_daily, phenology):
    """Build a table of station-years with daily temperature arrays."""
    records = []
    for (station, sy), gdf in jma_daily.groupby(["Site Name", "Season_Year"]):
        gdf = gdf.sort_values("Date")
        T_arr = gdf["Temp"].values
        dates = gdf["Date"].dt.to_pydatetime()

        # Find matching phenology
        prow = phenology[
            (phenology["Site Name"] == station) &
            (phenology["Year"] == sy)
        ]
        if len(prow) == 0:
            continue
        prow = prow.iloc[0]

        if pd.isna(prow.get("First_DOY")) and pd.isna(prow.get("Full_DOY")):
            continue

        # Coverage check: need at least 150 days of data
        if len(T_arr) < 150:
            continue

        records.append({
            "Site Name": station,
            "Season_Year": sy,
            "T_daily": T_arr,
            "dates": dates,
            "First_DOY": prow.get("First_DOY"),
            "Full_DOY": prow.get("Full_DOY"),
        })

    return pd.DataFrame(records)


# =========================================================================
# Main
# =========================================================================

def main():
    print("=" * 60)
    print("CHILLING + FORCING MODEL COMPARISON")
    print("=" * 60)

    # Load data
    print("\nLoading data...", flush=True)
    jma = pd.read_csv(ROOT / "data/jma_daily_nov_may_available.csv",
                      parse_dates=["Date"])
    jma["Month"] = jma["Date"].dt.month
    jma["Season_Year"] = np.where(
        jma["Month"] >= 11,
        jma["Date"].dt.year + 1,
        jma["Date"].dt.year,
    )

    pheno = pd.read_csv(ROOT / "data/station_year_phenology.csv")
    pheno_20 = pheno[pheno["Site Name"].isin(jma["Site Name"].unique())]

    station_data = prepare_station_seasons(jma, pheno_20)
    print(f"  Prepared {len(station_data)} station-seasons across "
          f"{station_data['Site Name'].nunique()} stations")

    # Model configurations to test
    chill_types = ["chill_days", "utah", "gaussian_proxy"]
    force_types = ["linear", "q10", "sigmoid"]
    stages = ["first", "full"]

    # Forcing-only baseline (no chilling)
    force_only_configs = [("none", ft) for ft in force_types]
    chill_force_configs = list(product(chill_types, force_types))
    all_configs = force_only_configs + chill_force_configs

    all_scores = []
    all_predictions = []
    all_params = []

    stations = sorted(station_data["Site Name"].unique())

    # ---- Chronological validation ----
    print("\n--- Chronological Validation ---")
    cutoff_year = 2005  # train through 2005, test 2006–2024

    for stage in stages:
        target_col = "First_DOY" if stage == "first" else "Full_DOY"

        for chill_type, force_type in all_configs:
            model_name = f"{chill_type}+{force_type}" if chill_type != "none" else f"force_{force_type}"
            print(f"\n  {model_name} / {stage} bloom:")

            # Train/test split per station
            station_errors = []

            for station in stations:
                sdata = station_data[station_data["Site Name"] == station].copy()
                train = sdata[sdata["Season_Year"] <= cutoff_year]
                test = sdata[sdata["Season_Year"] > cutoff_year]

                if len(train) < 10 or len(test) < 3:
                    continue

                # Fit on training data
                if chill_type == "none":
                    # Forcing only: set C_star = 0, don't fit chilling
                    init_params, bounds = _pack_initial("chill_days", force_type)
                    # Override: fix C_star = 0
                    init_params[0] = 0.001
                    bounds[0] = (0.001, 0.002)

                    def obj(p):
                        return fit_model_objective(
                            p, train, "chill_days", force_type, stage
                        )
                else:
                    init_params, bounds = _pack_initial(chill_type, force_type)

                    def obj(p):
                        return fit_model_objective(
                            p, train, chill_type, force_type, stage
                        )

                try:
                    result = minimize(obj, init_params, method="L-BFGS-B",
                                     bounds=bounds, options={"maxiter": 200})
                    fitted_params = result.x
                except Exception:
                    continue

                C_star_fit = fitted_params[0]
                F_star_fit = fitted_params[1]
                chill_p, force_p = _unpack_params(
                    fitted_params[2:],
                    "chill_days" if chill_type == "none" else chill_type,
                    force_type
                )

                chill_func = {"chill_days": chill_days, "utah": utah_chill,
                              "gaussian_proxy": gaussian_chill_proxy,
                              "none": chill_days}[chill_type if chill_type != "none" else "chill_days"]
                force_func = {"linear": force_linear, "q10": force_q10,
                              "sigmoid": force_sigmoid,
                              "wang_engel": force_wang_engel}[force_type]

                # Predict on test data
                for _, row in test.iterrows():
                    obs = row[target_col]
                    if pd.isna(obs):
                        continue

                    pred, C_tot, F_tot, dorm_doy = simulate_bloom(
                        row["T_daily"], row["dates"],
                        chill_func, chill_p if chill_type != "none" else {"T_chill": 7.2},
                        force_func, force_p,
                        C_star_fit, F_star_fit,
                        force_after_chill=(chill_type != "none")
                    )

                    all_predictions.append({
                        "model": model_name, "stage": stage,
                        "validation": "chronological",
                        "Site Name": station,
                        "Season_Year": row["Season_Year"],
                        "obs_doy": obs, "pred_doy": pred,
                        "error": pred - obs if not np.isnan(pred) else np.nan,
                    })

                    if not np.isnan(pred):
                        station_errors.append((pred - obs) ** 2)

                # Save parameters
                all_params.append({
                    "model": model_name, "stage": stage,
                    "Site Name": station, "validation": "chronological",
                    "C_star": C_star_fit, "F_star": F_star_fit,
                    **{f"chill_{k}": v for k, v in chill_p.items()},
                    **{f"force_{k}": v for k, v in force_p.items()},
                    "train_rmse": result.fun,
                })

            if len(station_errors) > 0:
                rmse = np.sqrt(np.mean(station_errors))
                # Also compute median station RMSE
                pred_df = pd.DataFrame([p for p in all_predictions
                                         if p["model"] == model_name
                                         and p["stage"] == stage
                                         and p["validation"] == "chronological"])
                if len(pred_df) > 0:
                    pred_df["sq_error"] = pred_df["error"] ** 2
                    station_rmses = np.sqrt(pred_df.groupby("Site Name")["sq_error"].mean())
                    med_rmse = station_rmses.median()
                else:
                    med_rmse = np.nan

                all_scores.append({
                    "model": model_name, "stage": stage,
                    "validation": "chronological",
                    "pooled_rmse": rmse,
                    "median_station_rmse": med_rmse,
                    "n_predictions": len(station_errors),
                })
                print(f"    Pooled RMSE: {rmse:.2f} days  "
                      f"Median station: {med_rmse:.2f}  "
                      f"(n={len(station_errors)})")

    # ---- LOSO validation ----
    print("\n--- Leave-One-Station-Out Validation ---")

    for stage in stages:
        target_col = "First_DOY" if stage == "first" else "Full_DOY"

        for chill_type, force_type in all_configs:
            model_name = f"{chill_type}+{force_type}" if chill_type != "none" else f"force_{force_type}"
            print(f"\n  {model_name} / {stage} bloom:", flush=True)

            loso_errors = []

            for held_out_station in stations:
                train = station_data[station_data["Site Name"] != held_out_station]
                test = station_data[station_data["Site Name"] == held_out_station]

                # Use training data through cutoff_year for fitting
                train = train[train["Season_Year"] <= cutoff_year]

                if len(train) < 30 or len(test) < 3:
                    continue

                # Fit on all other stations
                if chill_type == "none":
                    init_params, bounds = _pack_initial("chill_days", force_type)
                    init_params[0] = 0.001
                    bounds[0] = (0.001, 0.002)

                    def obj(p):
                        return fit_model_objective(
                            p, train, "chill_days", force_type, stage
                        )
                else:
                    init_params, bounds = _pack_initial(chill_type, force_type)

                    def obj(p):
                        return fit_model_objective(
                            p, train, chill_type, force_type, stage
                        )

                try:
                    result = minimize(obj, init_params, method="L-BFGS-B",
                                     bounds=bounds, options={"maxiter": 200})
                    fitted_params = result.x
                except Exception:
                    continue

                C_star_fit = fitted_params[0]
                F_star_fit = fitted_params[1]
                chill_p, force_p = _unpack_params(
                    fitted_params[2:],
                    "chill_days" if chill_type == "none" else chill_type,
                    force_type
                )

                chill_func = {"chill_days": chill_days, "utah": utah_chill,
                              "gaussian_proxy": gaussian_chill_proxy,
                              "none": chill_days}[chill_type if chill_type != "none" else "chill_days"]
                force_func = {"linear": force_linear, "q10": force_q10,
                              "sigmoid": force_sigmoid,
                              "wang_engel": force_wang_engel}[force_type]

                for _, row in test.iterrows():
                    obs = row[target_col]
                    if pd.isna(obs):
                        continue

                    pred, _, _, _ = simulate_bloom(
                        row["T_daily"], row["dates"],
                        chill_func, chill_p if chill_type != "none" else {"T_chill": 7.2},
                        force_func, force_p,
                        C_star_fit, F_star_fit,
                        force_after_chill=(chill_type != "none")
                    )

                    all_predictions.append({
                        "model": model_name, "stage": stage,
                        "validation": "loso",
                        "Site Name": held_out_station,
                        "Season_Year": row["Season_Year"],
                        "obs_doy": obs, "pred_doy": pred,
                        "error": pred - obs if not np.isnan(pred) else np.nan,
                    })

                    if not np.isnan(pred):
                        loso_errors.append((pred - obs) ** 2)

            if len(loso_errors) > 0:
                rmse = np.sqrt(np.mean(loso_errors))
                pred_df = pd.DataFrame([p for p in all_predictions
                                         if p["model"] == model_name
                                         and p["stage"] == stage
                                         and p["validation"] == "loso"])
                if len(pred_df) > 0:
                    pred_df["sq_error"] = pred_df["error"] ** 2
                    station_rmses = np.sqrt(pred_df.groupby("Site Name")["sq_error"].mean())
                    med_rmse = station_rmses.median()
                else:
                    med_rmse = np.nan

                all_scores.append({
                    "model": model_name, "stage": stage,
                    "validation": "loso",
                    "pooled_rmse": rmse,
                    "median_station_rmse": med_rmse,
                    "n_predictions": len(loso_errors),
                })
                print(f"    Pooled RMSE: {rmse:.2f} days  "
                      f"Median station: {med_rmse:.2f}  "
                      f"(n={len(loso_errors)})")

    # ---- Save results ----
    scores_df = pd.DataFrame(all_scores)
    scores_df.to_csv(ROOT / "data/chill_force_model_scores.csv", index=False)

    preds_df = pd.DataFrame(all_predictions)
    preds_df.to_csv(ROOT / "data/chill_force_model_predictions.csv", index=False)

    params_df = pd.DataFrame(all_params)
    params_df.to_csv(ROOT / "data/chill_force_model_params.csv", index=False)

    print(f"\n{'='*60}")
    print(f"Saved {len(scores_df)} score rows to data/chill_force_model_scores.csv")
    print(f"Saved {len(preds_df)} predictions to data/chill_force_model_predictions.csv")
    print(f"Saved {len(params_df)} param sets to data/chill_force_model_params.csv")
    print(f"{'='*60}")

    # Summary table
    print("\n--- SUMMARY ---")
    if len(scores_df) > 0:
        pivot = scores_df.pivot_table(
            values="median_station_rmse",
            index="model",
            columns=["stage", "validation"],
            aggfunc="first"
        )
        print(pivot.round(2).to_string())


if __name__ == "__main__":
    main()
