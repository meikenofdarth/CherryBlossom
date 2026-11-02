"""Sequential Chill + Force model comparison — grid-search variant.

Compares forcing-only models against chilling+forcing sequential models
using the same grid-search + threshold-from-training approach that worked
for the existing Q10 fits.  Avoids the unstable continuous optimization
that caused implausible errors in the earlier prototype.

Chilling models (computed from daily mean T):
    1. Chill-days: daily chill unit = max(T_chill - T_daily, 0)
    2. Utah model: piecewise weight function (Richardson 1974)

Each chilling model uses a candidate grid of chilling thresholds (C*).
Once C >= C*, forcing begins.  For forcing-only models, forcing starts
at a fixed calendar date (Nov 1, Dec 1, Jan 1, or Feb 1).

Forcing models (from existing work):
    1. Linear degree-day: max(T - T_base, 0)
    2. Q10 exponential: exp(beta * T)

For each configuration, accumulated forcing at each observed bloom is
computed.  The station-specific forcing threshold F* is the median
accumulation at observed bloom dates.  Held-out bloom is predicted as
the first day accumulation exceeds the training-calibrated F*.

Validation:
    - Chronological (train <= 2005, test 2006-2024)
    - Leave-one-station-out (LOSO)

This is an exploratory parameter sweep. Selecting the best configuration
from these reported holdouts is optimistic; use the earlier
validate_chill_forcing_models.py results for claims about model transfer.
The chill-days rule is a crude temperature proxy, not chill hours or a
validated species-specific dormancy model.

Run:
    python3 scripts/fit_chill_force_grid.py
"""

from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
STATIONS_FILE = ROOT / "data/jma_daily_station_ids.csv"

OUT_SCORES = ROOT / "data/chill_force_grid_scores.csv"
OUT_PREDICTIONS = ROOT / "data/chill_force_grid_predictions.csv"

MIN_COVERAGE = 0.95
CUTOFF_YEAR = 2005


# =========================================================================
# Chilling functions
# =========================================================================

def chill_days_rate(T, T_chill):
    """Simple chill-day accumulation rate per day."""
    return np.maximum(T_chill - T, 0.0)


def utah_rate(T):
    """Utah chill-unit model (Richardson et al. 1974)."""
    w = np.zeros_like(T, dtype=float)
    w[(T > 1.4) & (T <= 2.4)] = 0.5
    w[(T > 2.4) & (T <= 9.1)] = 1.0
    w[(T > 9.1) & (T <= 12.4)] = 0.5
    w[(T > 15.9) & (T <= 18.0)] = -0.5
    w[T > 18.0] = -1.0
    return w


# =========================================================================
# Forcing functions
# =========================================================================

def force_dd(T, T_base):
    """Linear degree-day forcing rate."""
    return np.maximum(T - T_base, 0.0)


def force_q10(T, beta):
    """Q10 exponential forcing rate."""
    return np.exp(beta * T)


# =========================================================================
# Simulation
# =========================================================================

def accumulate_forcing(T_season, months, chill_func, chill_params, C_star,
                       force_func, force_params, force_start_month=None):
    """Compute cumulative forcing for a full season.

    If chill_func is not None, forcing starts when cumulative chilling
    exceeds C_star.  Otherwise, forcing starts at force_start_month.

    Returns array of cumulative forcing at each day.
    """
    T_season = np.asarray(T_season, dtype=float)
    months = np.asarray(months)
    n = len(T_season)
    F_cum = np.zeros(n, dtype=float)

    if chill_func is not None:
        # Keep negative Utah units: warm conditions can negate previously
        # accumulated chill in that model. chill_days_rate is already
        # nonnegative by definition.
        chill_rate = chill_func(T_season, **chill_params)
        release = np.flatnonzero(np.cumsum(chill_rate) >= C_star)
        if not len(release):
            return F_cum
        start_idx = int(release[0])
    elif force_start_month is not None:
        starts = np.flatnonzero(months >= force_start_month)
        if not len(starts):
            return F_cum
        start_idx = int(starts[0])
    else:
        start_idx = 0

    force_rate = np.maximum(force_func(T_season[start_idx:], **force_params), 0.0)
    F_cum[start_idx:] = np.cumsum(force_rate)
    return F_cum


def predict_bloom_doy(F_cum, doys, F_star):
    """First day where cumulative forcing >= F_star."""
    above = np.where(F_cum >= F_star)[0]
    if len(above) == 0:
        return np.nan
    return float(doys[above[0]])


# =========================================================================
# Data preparation
# =========================================================================

def load_seasons():
    """Load and index daily temperatures by station and season-year."""
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date", "Temp"])

    stations = pd.read_csv(STATIONS_FILE)["Site Name"].tolist()
    pheno = pd.read_csv(PHENOLOGY)
    pheno = pheno[pheno["Site Name"].isin(stations)]

    seasons = {}
    for site in stations:
        sdf = daily[daily["Site Name"] == site].set_index("Date")["Temp"]
        for year in range(1954, 2025):
            start = pd.Timestamp(year=year - 1, month=11, day=1)
            end = pd.Timestamp(year=year, month=5, day=31)
            season_dates = pd.date_range(start, end, freq="D")
            # pandas may expose a read-only view here; interpolation below
            # mutates the array, so take an explicit copy.
            temps = sdf.reindex(season_dates).to_numpy(dtype=float, copy=True)
            coverage = float(np.isfinite(temps).mean())
            if coverage < MIN_COVERAGE:
                continue

            prow = pheno[(pheno["Site Name"] == site) & (pheno["Year"] == year)]
            if len(prow) == 0:
                continue
            prow = prow.iloc[0]
            first_doy = prow.get("First_DOY")
            full_doy = prow.get("Full_DOY")
            if pd.isna(first_doy) and pd.isna(full_doy):
                continue

            months = season_dates.month.to_numpy()
            doys = np.array([d.timetuple().tm_yday for d in season_dates])
            # For Nov/Dec, use negative DOYs for continuity
            for j in range(len(doys)):
                if months[j] >= 11:
                    doys[j] = doys[j] - 365

            # Fill NaN temps with interpolation
            nan_mask = ~np.isfinite(temps)
            if nan_mask.any():
                x = np.arange(len(temps))
                temps[nan_mask] = np.interp(x[nan_mask], x[~nan_mask],
                                            temps[~nan_mask])

            lat = prow.get("Latitude", np.nan)
            seasons[(site, year)] = {
                "Site Name": site,
                "Season_Year": year,
                "T_daily": temps,
                "months": months,
                "doys": doys,
                "First_DOY": first_doy,
                "Full_DOY": full_doy,
                "Latitude": lat,
            }

    return seasons


# =========================================================================
# Model configurations
# =========================================================================

def get_configs():
    """Return model configurations to compare."""
    configs = []

    # Force-only models with different start months
    for start_month in [11, 12, 1, 2]:
        for T_base in [0, 3, 5]:
            configs.append({
                "name": f"DD_base{T_base}_start{start_month}",
                "chill_func": None,
                "chill_params": {},
                "C_star": 0,
                "force_func": force_dd,
                "force_params": {"T_base": T_base},
                "force_start_month": start_month,
            })
        for beta in [0.01, 0.025, 0.05, 0.1]:
            configs.append({
                "name": f"Q10_beta{beta}_start{start_month}",
                "chill_func": None,
                "chill_params": {},
                "C_star": 0,
                "force_func": force_q10,
                "force_params": {"beta": beta},
                "force_start_month": start_month,
            })

    # Chill-days + forcing
    for T_chill in [5, 7.2, 10]:
        for C_star in [20, 50, 100, 150, 200]:
            for T_base in [0, 3, 5]:
                configs.append({
                    "name": f"ChillDays_Tc{T_chill}_C{C_star}_DD_Tb{T_base}",
                    "chill_func": chill_days_rate,
                    "chill_params": {"T_chill": T_chill},
                    "C_star": C_star,
                    "force_func": force_dd,
                    "force_params": {"T_base": T_base},
                    "force_start_month": None,
                })
            for beta in [0.01, 0.025, 0.05, 0.1]:
                configs.append({
                    "name": f"ChillDays_Tc{T_chill}_C{C_star}_Q10_b{beta}",
                    "chill_func": chill_days_rate,
                    "chill_params": {"T_chill": T_chill},
                    "C_star": C_star,
                    "force_func": force_q10,
                    "force_params": {"beta": beta},
                    "force_start_month": None,
                })

    # Utah + forcing
    for C_star in [20, 50, 80, 100, 150]:
        for T_base in [0, 3, 5]:
            configs.append({
                "name": f"Utah_C{C_star}_DD_Tb{T_base}",
                "chill_func": utah_rate,
                "chill_params": {},
                "C_star": C_star,
                "force_func": force_dd,
                "force_params": {"T_base": T_base},
                "force_start_month": None,
            })
        for beta in [0.01, 0.025, 0.05, 0.1]:
            configs.append({
                "name": f"Utah_C{C_star}_Q10_b{beta}",
                "chill_func": utah_rate,
                "chill_params": {},
                "C_star": C_star,
                "force_func": force_q10,
                "force_params": {"beta": beta},
                "force_start_month": None,
            })

    return configs


# =========================================================================
# Validation
# =========================================================================

def evaluate_config(config, seasons, stage):
    """Evaluate a single model config with chronological and LOSO validation.

    Returns (scores_list, predictions_list).
    """
    doy_col = "First_DOY" if stage == "first" else "Full_DOY"
    scores = []
    predictions = []

    # Group by station
    by_station = {}
    for (site, year), s in seasons.items():
        if pd.isna(s[doy_col]):
            continue
        by_station.setdefault(site, []).append(s)

    # Each season's curve depends only on weather and model configuration.
    # Cache it once instead of recomputing it for every validation fold.
    forcing_curves = {
        (r["Site Name"], r["Season_Year"]): accumulate_forcing(
            r["T_daily"], r["months"], config["chill_func"],
            config["chill_params"], config["C_star"], config["force_func"],
            config["force_params"], config.get("force_start_month"),
        )
        for records in by_station.values() for r in records
    }

    # --- Chronological validation ---
    station_rmses_chrono = []
    for site, records in by_station.items():
        train = [r for r in records if r["Season_Year"] <= CUTOFF_YEAR]
        test = [r for r in records if r["Season_Year"] > CUTOFF_YEAR]
        if len(train) < 15 or len(test) < 5:
            continue

        # Compute F at observed bloom for training events → calibrate F*
        F_at_bloom = []
        for r in train:
            F_cum = forcing_curves[(r["Site Name"], r["Season_Year"])]
            obs_doy = r[doy_col]
            # Find index for this DOY
            idx = np.where(r["doys"] == int(obs_doy))[0]
            if len(idx) == 0:
                idx = np.argmin(np.abs(r["doys"] - obs_doy))
            else:
                idx = idx[0]
            F_at_bloom.append(F_cum[idx])

        F_star = np.median(F_at_bloom)
        if F_star <= 0 or not np.isfinite(F_star):
            continue

        # Predict test events
        for r in test:
            F_cum = forcing_curves[(r["Site Name"], r["Season_Year"])]
            pred_doy = predict_bloom_doy(F_cum, r["doys"], F_star)
            missed_window = not np.isfinite(pred_doy)
            if missed_window:
                # The event did not occur within the modeled Nov--May season.
                # Score it as right-censored at June 1 rather than dropping an
                # inconvenient test case from the RMSE.
                pred_doy = float(r["doys"][-1] + 1)
            obs_doy = r[doy_col]

            predictions.append({
                "validation": "chronological",
                "model": config["name"],
                "stage": stage,
                "Site Name": site,
                "Season_Year": r["Season_Year"],
                "actual_doy": obs_doy,
                "predicted_doy": pred_doy,
                "error": (pred_doy - obs_doy) if np.isfinite(pred_doy) else np.nan,
                "missed_window": missed_window,
            })

        test_preds = [p for p in predictions
                      if p["Site Name"] == site
                      and p["validation"] == "chronological"
                      and p["model"] == config["name"]
                      and p["stage"] == stage]
        if test_preds:
            sq_err = [(p["actual_doy"] - p["predicted_doy"]) ** 2 for p in test_preds]
            station_rmses_chrono.append(np.sqrt(np.mean(sq_err)))

    if station_rmses_chrono:
        scores.append({
            "validation": "chronological",
            "model": config["name"],
            "stage": stage,
            "median_station_rmse": float(np.median(station_rmses_chrono)),
            "mean_station_rmse": float(np.mean(station_rmses_chrono)),
            "n_stations": len(station_rmses_chrono),
            "n_predictions": sum(1 for p in predictions
                                 if p["validation"] == "chronological"
                                 and p["model"] == config["name"]
                                 and p["stage"] == stage),
            "n_missed_window": sum(1 for p in predictions
                                   if p["validation"] == "chronological"
                                   and p["model"] == config["name"]
                                   and p["stage"] == stage
                                   and p["missed_window"]),
        })

    # --- LOSO validation ---
    all_stations = sorted(by_station.keys())
    station_rmses_loso = []

    for held_out in all_stations:
        # Train on all other stations (all years)
        train_records = [r for s, records in by_station.items()
                         if s != held_out for r in records]
        test_records = by_station[held_out]

        if len(train_records) < 40 or len(test_records) < 5:
            continue

        # Calibrate F* from training stations
        F_at_bloom = []
        for r in train_records:
            F_cum = forcing_curves[(r["Site Name"], r["Season_Year"])]
            obs_doy = r[doy_col]
            idx = np.where(r["doys"] == int(obs_doy))[0]
            if len(idx) == 0:
                idx = np.argmin(np.abs(r["doys"] - obs_doy))
            else:
                idx = idx[0]
            F_at_bloom.append(F_cum[idx])

        F_star = np.median(F_at_bloom)
        if F_star <= 0 or not np.isfinite(F_star):
            continue

        # Predict held-out station
        sq_errors = []
        for r in test_records:
            F_cum = forcing_curves[(r["Site Name"], r["Season_Year"])]
            pred_doy = predict_bloom_doy(F_cum, r["doys"], F_star)
            missed_window = not np.isfinite(pred_doy)
            if missed_window:
                pred_doy = float(r["doys"][-1] + 1)
            obs_doy = r[doy_col]

            predictions.append({
                "validation": "loso",
                "model": config["name"],
                "stage": stage,
                "Site Name": held_out,
                "Season_Year": r["Season_Year"],
                "actual_doy": obs_doy,
                "predicted_doy": pred_doy,
                "error": (pred_doy - obs_doy) if np.isfinite(pred_doy) else np.nan,
                "missed_window": missed_window,
            })

            sq_errors.append((pred_doy - obs_doy) ** 2)

        if sq_errors:
            station_rmses_loso.append(np.sqrt(np.mean(sq_errors)))

    if station_rmses_loso:
        scores.append({
            "validation": "loso",
            "model": config["name"],
            "stage": stage,
            "median_station_rmse": float(np.median(station_rmses_loso)),
            "mean_station_rmse": float(np.mean(station_rmses_loso)),
            "n_stations": len(station_rmses_loso),
            "n_predictions": sum(1 for p in predictions
                                 if p["validation"] == "loso"
                                 and p["model"] == config["name"]
                                 and p["stage"] == stage),
            "n_missed_window": sum(1 for p in predictions
                                   if p["validation"] == "loso"
                                   and p["model"] == config["name"]
                                   and p["stage"] == stage
                                   and p["missed_window"]),
        })

    return scores, predictions


def main():
    print("=" * 70)
    print("SEQUENTIAL CHILL + FORCE MODEL GRID SEARCH")
    print("=" * 70)

    print("\nLoading seasons...", flush=True)
    seasons = load_seasons()
    print(f"  Loaded {len(seasons)} station-seasons")

    configs = get_configs()
    print(f"  {len(configs)} model configurations to evaluate")

    all_scores = []
    all_preds = []

    for stage in ["first", "full"]:
        print(f"\n{'='*50}")
        print(f"  Stage: {stage} bloom")
        print(f"{'='*50}")

        for i, config in enumerate(configs):
            scores, preds = evaluate_config(config, seasons, stage)
            all_scores.extend(scores)
            all_preds.extend(preds)

            if scores and (i + 1) % 20 == 0:
                # Progress report
                chrono = [s for s in scores if s["validation"] == "chronological"]
                loso = [s for s in scores if s["validation"] == "loso"]
                c_rmse = chrono[0]["median_station_rmse"] if chrono else np.nan
                l_rmse = loso[0]["median_station_rmse"] if loso else np.nan
                print(f"  [{i+1:3d}/{len(configs)}] {config['name']:50s}  "
                      f"chrono={c_rmse:.2f}  loso={l_rmse:.2f}")

    # Save
    scores_df = pd.DataFrame(all_scores)
    preds_df = pd.DataFrame(all_preds)

    scores_df.to_csv(OUT_SCORES, index=False)
    preds_df.to_csv(OUT_PREDICTIONS, index=False)

    print(f"\n{'='*70}")
    print(f"Saved {len(scores_df)} score rows → {OUT_SCORES.name}")
    print(f"Saved {len(preds_df)} predictions → {OUT_PREDICTIONS.name}")

    # Best models summary
    if len(scores_df) > 0:
        print("\n--- TOP 10 CHRONOLOGICAL (median station RMSE, days) ---")
        for stage in ["first", "full"]:
            subset = scores_df[
                (scores_df["validation"] == "chronological") &
                (scores_df["stage"] == stage)
            ].nsmallest(10, "median_station_rmse")
            print(f"\n  {stage} bloom:")
            for _, row in subset.iterrows():
                print(f"    {row['model']:50s}  {row['median_station_rmse']:.2f} "
                      f"(n_sta={row['n_stations']})")

        print("\n--- TOP 10 LOSO (median station RMSE, days) ---")
        for stage in ["first", "full"]:
            subset = scores_df[
                (scores_df["validation"] == "loso") &
                (scores_df["stage"] == stage)
            ].nsmallest(10, "median_station_rmse")
            print(f"\n  {stage} bloom:")
            for _, row in subset.iterrows():
                print(f"    {row['model']:50s}  {row['median_station_rmse']:.2f} "
                      f"(n_sta={row['n_stations']})")

    # Compare best force-only vs best chill+force
    print("\n--- FORCE-ONLY vs CHILL+FORCE (best of each) ---")
    for val in ["chronological", "loso"]:
        for stage in ["first", "full"]:
            subset = scores_df[
                (scores_df["validation"] == val) &
                (scores_df["stage"] == stage)
            ]
            if len(subset) == 0:
                continue

            force_only = subset[subset["model"].str.startswith(("DD_", "Q10_"))]
            chill_force = subset[~subset["model"].str.startswith(("DD_", "Q10_"))]

            if len(force_only) > 0 and len(chill_force) > 0:
                best_fo = force_only.nsmallest(1, "median_station_rmse").iloc[0]
                best_cf = chill_force.nsmallest(1, "median_station_rmse").iloc[0]
                diff = best_cf["median_station_rmse"] - best_fo["median_station_rmse"]
                print(f"  {val:15s} {stage:5s}  "
                      f"Force-only: {best_fo['median_station_rmse']:.2f} "
                      f"({best_fo['model'][:40]})  "
                      f"Chill+Force: {best_cf['median_station_rmse']:.2f} "
                      f"({best_cf['model'][:40]})  "
                      f"Δ={diff:+.2f}")


if __name__ == "__main__":
    main()
