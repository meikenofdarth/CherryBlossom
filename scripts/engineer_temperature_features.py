"""Engineer beyond-mean temperature features for each station-season.

Reads the multi-variable Open-Meteo daily data and produces per-station,
per-bloom-season summary features that capture the *distribution* of
temperature exposure, not just its mean.

Usage:
    python3 scripts/engineer_temperature_features.py

Requires:
    data/openmeteo_multivar_nov_may.csv   (from fetch_openmeteo_multivar.py)
    data/station_year_phenology.csv

Output:
    data/temperature_features.csv         (station × season feature matrix)
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
WEATHER = ROOT / "data/openmeteo_multivar_nov_may.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
OUTPUT = ROOT / "data/temperature_features.csv"

# A "bloom season" for year Y runs from November 1 of year Y-1 to May 31
# of year Y, matching the existing project convention.
SEASON_START_MONTH = 11   # November of the *prior* year
SEASON_END_MONTH = 5      # May of the bloom year


def assign_bloom_season(dates: pd.Series) -> pd.Series:
    """Map each date to the bloom year whose season it belongs to.

    Nov–Dec of year Y  → bloom season Y+1
    Jan–May of year Y  → bloom season Y
    """
    month = dates.dt.month
    year = dates.dt.year
    return np.where(month >= SEASON_START_MONTH, year + 1, year)


# ---------------------------------------------------------------------------
# Temperature sub-period definitions
# ---------------------------------------------------------------------------
# We define biologically meaningful sub-periods rather than arbitrary windows.
SUBPERIODS = {
    "Nov":      (11, 11),      # early autumn chilling
    "Dec":      (12, 12),      # deep winter chilling
    "Jan":      (1, 1),        # deep winter chilling
    "Feb":      (2, 2),        # late winter / early forcing
    "Mar":      (3, 3),        # primary forcing
    "Apr":      (4, 4),        # late forcing (northern stations)
    "NovDec":   (11, 12),      # autumn chilling window
    "JanFeb":   (1, 2),        # winter
    "FebMar":   (2, 3),        # legacy comparison window
    "MarApr":   (3, 4),        # forcing window
    "NovFeb":   (11, 2),       # full chilling season
    "Full":     (11, 5),       # entire Nov–May season
}


def month_in_range(month: pd.Series, start: int, end: int) -> pd.Series:
    """Boolean mask for months in [start, end], wrapping around Dec→Jan."""
    if start <= end:
        return (month >= start) & (month <= end)
    else:  # e.g. Nov(11)–Feb(2)
        return (month >= start) | (month <= end)


def compute_features(group: pd.DataFrame) -> dict:
    """Compute temperature-distribution features for one station-season."""
    feats: dict = {}

    t_mean = group["Temp_Mean"]
    t_max = group["Temp_Max"]
    t_min = group["Temp_Min"]
    dtr = t_max - t_min                    # daily temperature range
    month = group["Date"].dt.month

    # ---- 1. Basic stats per sub-period ----------------------------------
    for name, (m_start, m_end) in SUBPERIODS.items():
        mask = month_in_range(month, m_start, m_end)
        sub = t_mean[mask]
        if sub.empty:
            for sfx in ("_mean", "_std", "_min", "_max",
                         "_p10", "_p90", "_dtr_mean"):
                feats[f"T_{name}{sfx}"] = np.nan
            continue
        feats[f"T_{name}_mean"] = sub.mean()
        feats[f"T_{name}_std"] = sub.std()
        feats[f"T_{name}_min"] = sub.min()
        feats[f"T_{name}_max"] = sub.max()
        feats[f"T_{name}_p10"] = np.nanpercentile(sub, 10)
        feats[f"T_{name}_p90"] = np.nanpercentile(sub, 90)
        feats[f"T_{name}_dtr_mean"] = dtr[mask].mean()

    # ---- 2. Degree-day accumulations ------------------------------------
    for base in (0, 2, 5):
        gdd = np.maximum(t_mean - base, 0).sum()
        feats[f"GDD_base{base}"] = gdd

    # ---- 3. Chilling proxies (daily resolution) -------------------------
    # Simple chill-day count: days where 0 <= Tmean <= 7.2
    feats["Chill_Days_0_7"] = ((t_mean >= 0) & (t_mean <= 7.2)).sum()
    # Broader chill range used in some models
    feats["Chill_Days_m2_12"] = ((t_mean >= -2) & (t_mean <= 12)).sum()
    # Cold days below 0
    feats["Frost_Days"] = (t_min < 0).sum()
    # Cold days below -5
    feats["Hard_Frost_Days"] = (t_min < -5).sum()

    # ---- 4. Extreme event counts ----------------------------------------
    # Warm extremes (Tmax > 15, 20)
    feats["Warm_Days_15"] = (t_max > 15).sum()
    feats["Warm_Days_20"] = (t_max > 20).sum()
    # Cold extremes (Tmin < -5, -10)
    feats["Cold_Days_m5"] = (t_min < -5).sum()
    feats["Cold_Days_m10"] = (t_min < -10).sum()

    # ---- 5. Spell durations (consecutive runs) --------------------------
    def max_consecutive(mask_series: pd.Series) -> int:
        """Length of longest consecutive True run."""
        if mask_series.empty:
            return 0
        groups = (mask_series != mask_series.shift()).cumsum()
        true_runs = mask_series.groupby(groups).sum()
        return int(true_runs.max()) if not true_runs.empty else 0

    feats["Max_Warm_Spell"] = max_consecutive(t_max > 15)
    feats["Max_Cold_Spell"] = max_consecutive(t_min < 0)
    feats["Max_Freeze_Spell"] = max_consecutive(t_min < -5)

    # ---- 6. Rate of temperature change ----------------------------------
    delta_t = t_mean.diff()
    feats["T_Delta_Mean"] = delta_t.mean()
    feats["T_Delta_Std"] = delta_t.std()
    feats["T_Delta_Max"] = delta_t.max()       # largest day-to-day warming
    feats["T_Delta_Min"] = delta_t.min()       # largest day-to-day cooling
    # Count of abrupt changes (|ΔT| > 5°C in one day)
    feats["Abrupt_Change_5C"] = (delta_t.abs() > 5).sum()

    # ---- 7. Late-season events (Feb–Apr) --------------------------------
    late_mask = month_in_range(month, 2, 4)
    if late_mask.any():
        late_tmin = t_min[late_mask]
        late_tmax = t_max[late_mask]
        feats["Late_Frost_Count"] = (late_tmin < 0).sum()
        feats["Late_Warm_Event_20"] = (late_tmax > 20).sum()
    else:
        feats["Late_Frost_Count"] = np.nan
        feats["Late_Warm_Event_20"] = np.nan

    # ---- 8. Non-temperature variables (if available) --------------------
    for col, feat_prefix in [
        ("Humidity_Mean", "Humid"),
        ("Pressure_MSL", "Press"),
        ("Precip_mm", "Precip"),
        ("Sunshine_h", "Sun"),
        ("Wind_Max_ms", "Wind"),
    ]:
        if col in group.columns:
            vals = group[col].dropna()
            if not vals.empty:
                feats[f"{feat_prefix}_Full_mean"] = vals.mean()
                feats[f"{feat_prefix}_Full_std"] = vals.std()
                # Also compute for FebMar
                fm_mask = month_in_range(
                    group.loc[vals.index, "Date"].dt.month, 2, 3)
                fm_vals = vals[fm_mask]
                if not fm_vals.empty:
                    feats[f"{feat_prefix}_FebMar_mean"] = fm_vals.mean()
                else:
                    feats[f"{feat_prefix}_FebMar_mean"] = np.nan
            else:
                feats[f"{feat_prefix}_Full_mean"] = np.nan
                feats[f"{feat_prefix}_Full_std"] = np.nan
                feats[f"{feat_prefix}_FebMar_mean"] = np.nan

    return feats


def main() -> None:
    if not WEATHER.exists():
        raise FileNotFoundError(
            f"{WEATHER} not found.  Run fetch_openmeteo_multivar.py first.")

    print("Loading weather data...", flush=True)
    weather = pd.read_csv(WEATHER, parse_dates=["Date"])
    weather["Bloom_Year"] = assign_bloom_season(weather["Date"])

    print("Loading phenology...", flush=True)
    phenology = pd.read_csv(PHENOLOGY)

    # Only keep station-seasons where we have phenology data
    pheno_keys = set(
        zip(phenology["Site Name"], phenology["Year"]))

    rows = []
    groups = weather.groupby(["Site Name", "Bloom_Year"])
    n_total = len(groups)
    for i, ((site, byear), grp) in enumerate(groups, 1):
        if (site, byear) not in pheno_keys:
            continue
        if len(grp) < 100:
            # Skip seasons with very sparse daily coverage
            continue
        grp = grp.sort_values("Date").reset_index(drop=True)
        feats = compute_features(grp)
        feats["Site Name"] = site
        feats["Year"] = byear
        feats["N_Days"] = len(grp)
        # Add elevation from the first row
        feats["Elevation_m"] = grp["Elevation_m"].iloc[0]
        rows.append(feats)
        if i % 100 == 0 or i == n_total:
            print(f"  {i}/{n_total} groups processed", flush=True)

    features = pd.DataFrame(rows)
    # Move identifiers to front
    id_cols = ["Site Name", "Year", "N_Days", "Elevation_m"]
    other_cols = [c for c in features.columns if c not in id_cols]
    features = features[id_cols + other_cols]

    features.to_csv(OUTPUT, index=False)
    print(f"\nSaved {len(features)} station-seasons to {OUTPUT.relative_to(ROOT)}")

    # Quick summary
    print(f"\nStations: {features['Site Name'].nunique()}")
    print(f"Years: {features['Year'].min()}–{features['Year'].max()}")
    print(f"Feature columns: {len(other_cols)}")
    print(f"Sample features: {other_cols[:10]}")


if __name__ == "__main__":
    main()
