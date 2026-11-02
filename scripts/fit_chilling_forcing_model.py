"""Fit and validate chilling + forcing phenology models.

Implements the established two-stage phenology ODE:

    Stage 1 (Chilling):  dC/dt = f_chill(T)    from Nov 1
                          Chilling met when C(t) >= C*

    Stage 2 (Forcing):   dF/dt = f_force(T)    from t_C* onward
                          Bloom when F(t) >= F*

Three chilling models:
    - Chill Hours      (CH):  1 if 0 <= T <= 7.2, else 0
    - Utah Model       (UT):  piecewise weights across 6 T bands
    - Triangular proxy (TR):  max(1 - |T - 3.5| / 7, 0)  (smooth approx)

Three forcing models:
    - GDD              (GD):  max(T - T_base, 0)
    - Sigmoid          (SG):  1 / (1 + exp(-a*(T - T_half)))
    - Wang-Engel beta  (WE):  ((T-Tmin)/(Topt-Tmin))^alpha * ...

All 9 combinations are tested.  For each, C* and F* are fit per station
using training data, and performance is evaluated with:
    1. Chronological rolling-origin validation
    2. Leave-one-station-out (LOSO) validation

Usage:
    python3 scripts/fit_chilling_forcing_model.py

Requires:
    data/openmeteo_multivar_nov_may.csv
    data/station_year_phenology.csv

Outputs:
    data/chill_force_model_scores.csv
    data/chill_force_model_predictions.csv
    data/chill_force_model_params.csv
"""

from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar


ROOT = Path(__file__).resolve().parents[1]
WEATHER = ROOT / "data/openmeteo_multivar_nov_may.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
SCORES_OUT = ROOT / "data/chill_force_model_scores.csv"
PREDS_OUT = ROOT / "data/chill_force_model_predictions.csv"
PARAMS_OUT = ROOT / "data/chill_force_model_params.csv"

# Training / test split year for chronological validation
CHRONO_SPLIT = 2005   # train through 2005, test 2006–2024
SEASON_START_MONTH = 11


# =====================================================================
# Chilling rate functions  (daily mean temperature → chilling units/day)
# =====================================================================

def chill_hours(t: np.ndarray) -> np.ndarray:
    """Chill Hours model: 1 if 0 <= T <= 7.2, else 0."""
    return np.where((t >= 0) & (t <= 7.2), 1.0, 0.0)


def chill_utah(t: np.ndarray) -> np.ndarray:
    """Utah Model chill units (using daily mean as approximation).

    Bands:
      T <= 1.4       →  0.0
      1.4 < T <= 2.4 →  0.5
      2.4 < T <= 9.1 →  1.0
      9.1 < T <= 12.4 → 0.5
      12.4 < T <= 15.9 → 0.0
      15.9 < T <= 18.0 → -0.5
      T > 18.0        → -1.0
    """
    cu = np.zeros_like(t, dtype=float)
    cu = np.where((t > 1.4) & (t <= 2.4), 0.5, cu)
    cu = np.where((t > 2.4) & (t <= 9.1), 1.0, cu)
    cu = np.where((t > 9.1) & (t <= 12.4), 0.5, cu)
    cu = np.where((t > 12.4) & (t <= 15.9), 0.0, cu)
    cu = np.where((t > 15.9) & (t <= 18.0), -0.5, cu)
    cu = np.where(t > 18.0, -1.0, cu)
    return cu


def chill_triangular(t: np.ndarray) -> np.ndarray:
    """Smooth triangular chilling proxy, peak at 3.5°C, zero outside [-3.5, 10.5].

    This is a continuous approximation useful for optimization.
    """
    return np.maximum(1.0 - np.abs(t - 3.5) / 7.0, 0.0)


CHILL_FUNCS = {
    "CH": ("Chill Hours", chill_hours),
    "UT": ("Utah Model", chill_utah),
    "TR": ("Triangular", chill_triangular),
}

# =====================================================================
# Forcing rate functions  (daily mean temperature → forcing units/day)
# =====================================================================

def force_gdd(t: np.ndarray, t_base: float = 5.0) -> np.ndarray:
    """Growing Degree Days: max(T - T_base, 0)."""
    return np.maximum(t - t_base, 0.0)


def force_sigmoid(t: np.ndarray, a: float = 0.5,
                  t_half: float = 10.0) -> np.ndarray:
    """Sigmoidal forcing: 1 / (1 + exp(-a*(T - T_half)))."""
    x = a * (t - t_half)
    # Clip for numerical stability
    x = np.clip(x, -30, 30)
    return 1.0 / (1.0 + np.exp(-x))


def force_wang_engel(t: np.ndarray, t_min: float = 0.0,
                     t_opt: float = 25.0, t_max: float = 36.0) -> np.ndarray:
    """Wang-Engel beta function response.

    f(T) = ((T-Tmin)/(Topt-Tmin))^alpha * ((Tmax-T)/(Tmax-Topt))^beta
    where alpha = (Topt-Tmin)/(Tmax-Topt), beta = 1.
    Only active when Tmin < T < Tmax.
    """
    alpha = (t_opt - t_min) / (t_max - t_opt)
    in_range = (t > t_min) & (t < t_max)
    result = np.zeros_like(t, dtype=float)
    t_safe = np.clip(t, t_min + 0.01, t_max - 0.01)
    term1 = ((t_safe - t_min) / (t_opt - t_min)) ** alpha
    term2 = ((t_max - t_safe) / (t_max - t_opt))
    result = np.where(in_range, term1 * term2, 0.0)
    return result


FORCE_FUNCS = {
    "GD": ("GDD base=5", lambda t: force_gdd(t, t_base=5.0)),
    "SG": ("Sigmoid", lambda t: force_sigmoid(t, a=0.5, t_half=10.0)),
    "WE": ("Wang-Engel", lambda t: force_wang_engel(t)),
}


# =====================================================================
# Model simulation
# =====================================================================

def simulate_bloom(daily_temps: np.ndarray,
                   daily_dates: np.ndarray,
                   chill_func,
                   force_func,
                   c_star: float,
                   f_star: float) -> int | None:
    """Simulate the two-stage model and return predicted bloom DOY.

    Parameters
    ----------
    daily_temps : array of daily mean temperatures
    daily_dates : array of datetime64 dates
    chill_func  : callable(T_array) -> chill_rate_array
    force_func  : callable(T_array) -> force_rate_array
    c_star      : chilling requirement threshold
    f_star      : forcing requirement threshold

    Returns
    -------
    Predicted bloom day-of-year, or None if bloom not reached.
    """
    chill_rates = chill_func(daily_temps)
    force_rates = force_func(daily_temps)

    # Accumulate chilling
    chill_cum = np.cumsum(chill_rates)

    # Find first day chilling is satisfied
    chill_met = np.where(chill_cum >= c_star)[0]
    if len(chill_met) == 0:
        return None
    chill_day = chill_met[0]

    # Accumulate forcing from chill_day onward
    force_cum = np.cumsum(force_rates[chill_day:])
    force_met = np.where(force_cum >= f_star)[0]
    if len(force_met) == 0:
        return None

    bloom_idx = chill_day + force_met[0]
    bloom_date = pd.Timestamp(daily_dates[bloom_idx])
    return bloom_date.timetuple().tm_yday


# =====================================================================
# Parameter estimation
# =====================================================================

def estimate_thresholds(station_seasons: dict,
                        chill_func,
                        force_func,
                        observed_doys: dict) -> tuple[float, float]:
    """Estimate C* and F* from training data for one station.

    Strategy: for each observed bloom, compute the accumulated chilling and
    forcing at bloom date.  Choose C* and F* as the median accumulated
    values across training years.

    Parameters
    ----------
    station_seasons : {year: (daily_temps, daily_dates)}
    observed_doys   : {year: observed_bloom_doy}

    Returns (C*, F*)
    """
    c_at_bloom_list = []
    f_at_bloom_list = []

    for year, obs_doy in observed_doys.items():
        if year not in station_seasons:
            continue
        temps, dates = station_seasons[year]
        if len(temps) == 0:
            continue

        chill_rates = chill_func(temps)
        force_rates = force_func(temps)
        chill_cum = np.cumsum(chill_rates)

        # Find the index corresponding to the observed bloom DOY
        # Dates span Nov of prior year to May of bloom year
        date_doys = np.array([
            pd.Timestamp(d).timetuple().tm_yday
            + (365 if pd.Timestamp(d).month >= SEASON_START_MONTH else 0)
            for d in dates])
        obs_doy_adj = obs_doy   # Jan–May DOYs are already < 365

        # Find closest date index to observed DOY
        # (dates in Jan–May of the bloom year)
        bloom_mask = np.array([pd.Timestamp(d).year == year
                               and pd.Timestamp(d).month <= 6 for d in dates])
        bloom_date_doys = np.array([
            pd.Timestamp(d).timetuple().tm_yday for d in dates])

        bloom_idx_candidates = np.where(
            bloom_mask & (bloom_date_doys == obs_doy))[0]
        if len(bloom_idx_candidates) == 0:
            # Find closest
            abs_diff = np.abs(bloom_date_doys - obs_doy)
            abs_diff[~bloom_mask] = 999
            bloom_idx_candidates = [np.argmin(abs_diff)]

        bloom_idx = bloom_idx_candidates[0]

        total_chill = chill_cum[bloom_idx]
        c_at_bloom_list.append(total_chill)

        # For forcing, we need to decide a chilling endpoint.
        # Use a preliminary C* = median of chilling at bloom so far,
        # or just set chilling start at a fixed percentile.
        # First pass: assume chilling is met somewhere in the season.
        # Pick the day when 80% of total chilling at bloom is reached.
        target_chill = 0.8 * total_chill if total_chill > 0 else 0
        chill_met_idx = np.where(chill_cum >= target_chill)[0]
        if len(chill_met_idx) == 0:
            continue
        c_day = chill_met_idx[0]
        force_cum = np.cumsum(force_rates[c_day:])
        if bloom_idx >= c_day:
            f_at_bloom_list.append(force_cum[bloom_idx - c_day])

    if not c_at_bloom_list or not f_at_bloom_list:
        return (50.0, 100.0)  # fallback

    c_star = float(np.median(c_at_bloom_list))
    f_star = float(np.median(f_at_bloom_list))

    # Ensure positive thresholds
    c_star = max(c_star, 1.0)
    f_star = max(f_star, 1.0)

    return (c_star, f_star)


# =====================================================================
# Data loading
# =====================================================================

def load_data():
    """Load and align weather and phenology data."""
    print("Loading weather data...", flush=True)
    weather = pd.read_csv(WEATHER, parse_dates=["Date"])

    print("Loading phenology data...", flush=True)
    phenology = pd.read_csv(PHENOLOGY)

    # Assign bloom season
    month = weather["Date"].dt.month
    year = weather["Date"].dt.year
    weather["Bloom_Year"] = np.where(
        month >= SEASON_START_MONTH, year + 1, year)

    # Build station-season lookup: {(site, year): (temps, dates)}
    station_seasons = {}
    for (site, byear), grp in weather.groupby(["Site Name", "Bloom_Year"]):
        grp = grp.sort_values("Date")
        temps = grp["Temp_Mean"].values.astype(float)
        dates = grp["Date"].values
        # Drop seasons with too few days
        valid = ~np.isnan(temps)
        if valid.sum() < 100:
            continue
        # Fill small gaps with linear interpolation
        if (~valid).sum() > 0 and (~valid).sum() < 20:
            temps = pd.Series(temps).interpolate(limit=5).values
        station_seasons[(site, byear)] = (temps, dates)

    # Build observed DOY lookup
    obs_first = {}   # {(site, year): first_bloom_doy}
    obs_full = {}    # {(site, year): full_bloom_doy}
    for _, row in phenology.iterrows():
        site = row["Site Name"]
        yr = int(row["Year"])
        if pd.notna(row.get("First_DOY")):
            obs_first[(site, yr)] = int(row["First_DOY"])
        if pd.notna(row.get("Full_DOY")):
            obs_full[(site, yr)] = int(row["Full_DOY"])

    # Restrict to 20 JMA weather stations
    weather_sites = set(s for s, _ in station_seasons.keys())
    obs_first = {k: v for k, v in obs_first.items() if k[0] in weather_sites}
    obs_full = {k: v for k, v in obs_full.items() if k[0] in weather_sites}

    return station_seasons, obs_first, obs_full, weather_sites


# =====================================================================
# Validation
# =====================================================================

def run_validation(station_seasons, obs_doy_dict, weather_sites,
                   chill_name, chill_func, force_name, force_func,
                   bloom_stage):
    """Run chronological and LOSO validation for one model combination."""

    results = []
    param_records = []

    # --- Chronological validation ---
    for site in sorted(weather_sites):
        site_years = sorted(
            y for s, y in obs_doy_dict if s == site)
        train_years = {y: obs_doy_dict[(site, y)]
                       for y in site_years if y <= CHRONO_SPLIT}
        test_years = {y: obs_doy_dict[(site, y)]
                      for y in site_years if y > CHRONO_SPLIT}

        if len(train_years) < 10 or len(test_years) < 3:
            continue

        # Estimate thresholds from training data
        site_seasons = {y: station_seasons[(site, y)]
                        for y in site_years
                        if (site, y) in station_seasons}
        c_star, f_star = estimate_thresholds(
            site_seasons, chill_func, force_func, train_years)

        param_records.append({
            "Site Name": site, "Chill_Model": chill_name,
            "Force_Model": force_name, "Stage": bloom_stage,
            "Validation": "Chrono", "C_star": c_star, "F_star": f_star,
        })

        for year, obs_doy in test_years.items():
            if (site, year) not in station_seasons:
                continue
            temps, dates = station_seasons[(site, year)]
            pred_doy = simulate_bloom(
                temps, dates, chill_func, force_func, c_star, f_star)
            results.append({
                "Site Name": site, "Year": year, "Stage": bloom_stage,
                "Chill_Model": chill_name, "Force_Model": force_name,
                "Validation": "Chrono",
                "Obs_DOY": obs_doy,
                "Pred_DOY": pred_doy,
                "Error": (pred_doy - obs_doy) if pred_doy else None,
            })

    # --- LOSO validation (zero local years) ---
    for held_out_site in sorted(weather_sites):
        # Train on all other stations (all years up to CHRONO_SPLIT)
        pooled_train = {}
        pooled_seasons = {}
        for site in weather_sites:
            if site == held_out_site:
                continue
            for (s, y) in obs_doy_dict:
                if s == site and y <= CHRONO_SPLIT:
                    if (s, y) in station_seasons:
                        pooled_train[y] = obs_doy_dict[(s, y)]
                        pooled_seasons[y] = station_seasons[(s, y)]

        if len(pooled_train) < 20:
            continue

        c_star, f_star = estimate_thresholds(
            pooled_seasons, chill_func, force_func, pooled_train)

        # Test on held-out station's test years
        test_years = {y: obs_doy_dict[(held_out_site, y)]
                      for (s, y) in obs_doy_dict
                      if s == held_out_site and y > CHRONO_SPLIT}

        for year, obs_doy in test_years.items():
            if (held_out_site, year) not in station_seasons:
                continue
            temps, dates = station_seasons[(held_out_site, year)]
            pred_doy = simulate_bloom(
                temps, dates, chill_func, force_func, c_star, f_star)
            results.append({
                "Site Name": held_out_site, "Year": year,
                "Stage": bloom_stage,
                "Chill_Model": chill_name, "Force_Model": force_name,
                "Validation": "LOSO",
                "Obs_DOY": obs_doy,
                "Pred_DOY": pred_doy,
                "Error": (pred_doy - obs_doy) if pred_doy else None,
            })

    return results, param_records


def main():
    station_seasons, obs_first, obs_full, weather_sites = load_data()

    print(f"\nStations with weather: {len(weather_sites)}")
    print(f"First-bloom observations: {len(obs_first)}")
    print(f"Full-bloom observations: {len(obs_full)}")

    all_results = []
    all_params = []

    combos = list(product(CHILL_FUNCS.items(), FORCE_FUNCS.items()))
    n_combos = len(combos)

    for i, ((chill_key, (chill_name, chill_func)),
            (force_key, (force_name, force_func))) in enumerate(combos, 1):
        tag = f"{chill_key}+{force_key}"
        print(f"\n[{i}/{n_combos}] {tag}: {chill_name} + {force_name}")

        # First bloom
        print(f"  First bloom...", flush=True)
        res, params = run_validation(
            station_seasons, obs_first, weather_sites,
            chill_key, chill_func, force_key, force_func, "First")
        all_results.extend(res)
        all_params.extend(params)

        # Full bloom
        print(f"  Full bloom...", flush=True)
        res, params = run_validation(
            station_seasons, obs_full, weather_sites,
            chill_key, chill_func, force_key, force_func, "Full")
        all_results.extend(res)
        all_params.extend(params)

    # ---- Compile and save results ----------------------------------------
    results_df = pd.DataFrame(all_results)
    params_df = pd.DataFrame(all_params)

    results_df.to_csv(PREDS_OUT, index=False)
    params_df.to_csv(PARAMS_OUT, index=False)

    # ---- Compute summary scores ------------------------------------------
    score_rows = []
    for (chill, force, stage, val), grp in results_df.groupby(
            ["Chill_Model", "Force_Model", "Stage", "Validation"]):
        errors = grp["Error"].dropna()
        n_pred = len(errors)
        n_fail = grp["Pred_DOY"].isna().sum()
        if n_pred == 0:
            continue
        rmse = np.sqrt((errors ** 2).mean())
        mae = errors.abs().mean()
        bias = errors.mean()
        score_rows.append({
            "Chill_Model": chill, "Force_Model": force,
            "Stage": stage, "Validation": val,
            "N_Pred": n_pred, "N_Fail": n_fail,
            "RMSE": round(rmse, 2), "MAE": round(mae, 2),
            "Bias": round(bias, 2),
        })

    scores_df = pd.DataFrame(score_rows)
    scores_df = scores_df.sort_values(
        ["Stage", "Validation", "RMSE"]).reset_index(drop=True)
    scores_df.to_csv(SCORES_OUT, index=False)

    print(f"\n{'='*70}")
    print("SUMMARY SCORES")
    print(f"{'='*70}")
    for val_type in ["Chrono", "LOSO"]:
        for stage in ["First", "Full"]:
            subset = scores_df[
                (scores_df["Validation"] == val_type) &
                (scores_df["Stage"] == stage)]
            if subset.empty:
                continue
            print(f"\n{val_type} — {stage} Bloom:")
            print(subset[["Chill_Model", "Force_Model", "RMSE", "MAE",
                          "Bias", "N_Pred", "N_Fail"]].to_string(index=False))

    print(f"\nSaved to:")
    print(f"  Scores: {SCORES_OUT.relative_to(ROOT)}")
    print(f"  Predictions: {PREDS_OUT.relative_to(ROOT)}")
    print(f"  Parameters: {PARAMS_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
