"""Engineer temperature-distribution features for the phenology analysis.

Answers the central question from suggestions.txt §4–5:
    "Does the temporal distribution and character of temperature exposure
     — including variability, extremes, warm spells, cold spells — matter
     beyond mean/cumulative temperature?"

For each station-year, computes features over biologically motivated windows:
    - CHILLING window:  Nov 1 – Dec 31  (dormancy/chilling phase)
    - TRANSITION window: Jan 1 – Feb 28  (late chilling / early forcing)
    - FORCING window:    Mar 1 – Apr 30  (active forcing → bloom)
    - PRE_BLOOM window:  30 days before median first-bloom DOY (station-specific)

Features per window:
    Basic:    mean T, cumulative degree-days (base 5°C), Tmin mean, Tmax mean
    Range:    mean DTR (Tmax-Tmin), DTR variance
    Variability: T std, T IQR, T range (max-min)
    Extremes: n_days < 0°C, n_days > 15°C, n_days < -5°C, n_days > 20°C
    Spells:   max consecutive warm (T>10°C) days, max consecutive cold (T<0°C) days
    Rate:     mean |ΔT|, max |ΔT| (day-to-day absolute change)
    Accumulation: cumulative cold exposure (sum of T where T<5), cumulative warm (sum of T where T>10)

Uses JMA daily mean T (all 20 stations) and Open-Meteo multivar for Tmin/Tmax
(available stations only).  JMA-only features are computed for all 20 stations;
Tmin/Tmax-based features for stations with multivar coverage.

Run:
    python3 scripts/engineer_temp_distribution_features.py

Outputs:
    data/temp_distribution_features.csv — station × year × feature table
    data/temp_distribution_feature_audit.csv — coverage/completeness summary
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# 1.  Load daily temperature data
# ---------------------------------------------------------------------------
print("Loading daily temperature data...", flush=True)

# JMA daily mean (primary)
jma = pd.read_csv(ROOT / "data/jma_daily_nov_may_available.csv",
                  parse_dates=["Date"])
jma = jma.rename(columns={"Temp": "Temp_Mean_JMA"})
jma = jma[["Site Name", "Date", "Temp_Mean_JMA"]].copy()
jma = jma.dropna(subset=["Temp_Mean_JMA"])

# Open-Meteo multivar (Tmin, Tmax, humidity, pressure, sunshine)
mv_path = ROOT / "data/openmeteo_multivar_nov_may.csv"
if mv_path.exists():
    mv = pd.read_csv(mv_path, parse_dates=["Date"])
    mv = mv[["Site Name", "Date", "Temp_Mean", "Temp_Max", "Temp_Min",
             "Humidity_Mean", "Pressure_MSL", "Sunshine_h"]].copy()
    mv = mv.rename(columns={
        "Temp_Mean": "Temp_Mean_OM",
        "Temp_Max": "Temp_Max_OM",
        "Temp_Min": "Temp_Min_OM",
    })
else:
    mv = pd.DataFrame()

# Merge on station + date
daily = jma.copy()
if len(mv) > 0:
    daily = daily.merge(mv, on=["Site Name", "Date"], how="left")

# Assign season-year (Nov–May → the year of the bloom, not the calendar year)
# Nov/Dec of year Y belong to season Y+1
daily["Month"] = daily["Date"].dt.month
daily["Season_Year"] = np.where(
    daily["Month"] >= 11,
    daily["Date"].dt.year + 1,
    daily["Date"].dt.year,
)

# Load phenology for station-specific median bloom DOY
pheno = pd.read_csv(ROOT / "data/station_year_phenology.csv")
pheno_20 = pheno[pheno["Site Name"].isin(daily["Site Name"].unique())]
pheno_20["Year"] = pd.to_numeric(pheno_20["Year"], errors="coerce")
# Define pre-bloom window endpoints from training climatology only. Do not let
# held-out bloom years determine the feature window used in validation.
pheno_train = pheno_20[pheno_20["Year"].between(1954, 1990)]
station_median_first = (pheno_train.groupby("Site Name")["First_DOY"]
                        .median().to_dict())

print(f"  JMA daily rows: {len(jma):,}")
print(f"  Open-Meteo multivar rows: {len(mv):,}")
print(f"  Merged daily rows: {len(daily):,}")
print(f"  Stations: {daily['Site Name'].nunique()}")
print(f"  Season-years: {daily['Season_Year'].nunique()}")


# ---------------------------------------------------------------------------
# 2.  Define windows and feature computations
# ---------------------------------------------------------------------------
def define_windows(station_name):
    """Return dict of window_name → (start_month, start_day, end_month, end_day)."""
    windows = {
        "chilling":   (11, 1, 12, 31),
        "transition": (1, 1, 2, 28),
        "forcing":    (3, 1, 4, 30),
    }
    # Pre-bloom window: 30 days before median first-bloom DOY
    med_doy = station_median_first.get(station_name, 100)
    if pd.notna(med_doy):
        # Convert DOY to approximate month/day
        from datetime import date as _d, timedelta
        bloom_date = _d(2001, 1, 1) + pd.Timedelta(days=int(med_doy) - 1)
        pre_start = bloom_date - pd.Timedelta(days=30)
        windows["pre_bloom"] = (pre_start.month, pre_start.day,
                                bloom_date.month, bloom_date.day)
    return windows


def max_consecutive(series, condition_func):
    """Max consecutive days where condition_func(value) is True."""
    mask = condition_func(series)
    if not mask.any():
        return 0
    groups = (~mask).cumsum()
    return mask.groupby(groups).sum().max()


def compute_features_for_window(df, has_minmax=False, has_humidity=False):
    """Compute temperature-distribution features for a window of daily data.

    df must have 'Temp_Mean_JMA' and optionally 'Temp_Max_OM', 'Temp_Min_OM'.
    Returns a dict of feature_name → value.
    """
    T = df["Temp_Mean_JMA"].dropna()
    n = len(T)
    if n < 10:
        return {}

    feats = {}
    feats["n_days"] = n
    feats["T_mean"] = T.mean()
    feats["T_std"] = T.std()
    feats["T_iqr"] = T.quantile(0.75) - T.quantile(0.25)
    feats["T_range"] = T.max() - T.min()
    feats["T_median"] = T.median()
    feats["T_skew"] = T.skew()

    # Degree-days (base 5°C — common for cherry)
    feats["dd5_sum"] = np.maximum(T - 5, 0).sum()
    feats["dd0_sum"] = np.maximum(T - 0, 0).sum()

    # Threshold counts
    feats["n_below_0"] = (T < 0).sum()
    feats["n_below_m5"] = (T < -5).sum()
    feats["n_above_10"] = (T > 10).sum()
    feats["n_above_15"] = (T > 15).sum()
    feats["n_above_20"] = (T > 20).sum()

    # Cold and warm accumulation
    feats["cold_sum"] = T[T < 5].sum()        # cumulative cold exposure
    feats["warm_sum"] = T[T > 10].sum()        # cumulative warm exposure

    # Consecutive spells
    feats["max_warm_spell"] = max_consecutive(T, lambda x: x > 10)
    feats["max_cold_spell"] = max_consecutive(T, lambda x: x < 0)
    feats["max_frost_spell"] = max_consecutive(T, lambda x: x < -5)

    # Day-to-day changes
    dT = T.diff().abs().dropna()
    if len(dT) > 0:
        feats["dT_mean"] = dT.mean()
        feats["dT_max"] = dT.max()
        feats["dT_std"] = dT.std()
    else:
        feats["dT_mean"] = np.nan
        feats["dT_max"] = np.nan
        feats["dT_std"] = np.nan

    # Rate of warming (linear trend in °C/day)
    if n >= 20:
        x = np.arange(n)
        slope = np.polyfit(x, T.values, 1)[0]
        feats["T_trend_per_day"] = slope
    else:
        feats["T_trend_per_day"] = np.nan

    # Diurnal temperature range (from Open-Meteo Tmin/Tmax if available)
    if has_minmax:
        Tmax = df["Temp_Max_OM"].dropna()
        Tmin = df["Temp_Min_OM"].dropna()
        if len(Tmax) > 10 and len(Tmin) > 10:
            DTR = df["Temp_Max_OM"] - df["Temp_Min_OM"]
            DTR = DTR.dropna()
            feats["DTR_mean"] = DTR.mean()
            feats["DTR_std"] = DTR.std()
            feats["Tmin_mean"] = Tmin.mean()
            feats["Tmax_mean"] = Tmax.mean()
            feats["n_frost_min"] = (Tmin < 0).sum()

    # Humidity summary (from Open-Meteo if available)
    if has_humidity and "Humidity_Mean" in df.columns:
        H = df["Humidity_Mean"].dropna()
        if len(H) > 10:
            feats["humidity_mean"] = H.mean()
            feats["humidity_std"] = H.std()

    # Pressure summary
    if has_humidity and "Pressure_MSL" in df.columns:
        P = df["Pressure_MSL"].dropna()
        if len(P) > 10:
            feats["pressure_mean"] = P.mean()
            feats["pressure_std"] = P.std()

    # Sunshine summary
    if has_humidity and "Sunshine_h" in df.columns:
        S = df["Sunshine_h"].dropna()
        if len(S) > 10:
            feats["sunshine_mean"] = S.mean()
            feats["sunshine_std"] = S.std()

    return feats


# ---------------------------------------------------------------------------
# 3.  Compute features for all station-years
# ---------------------------------------------------------------------------
print("\nComputing features...", flush=True)

records = []
audit = []

stations = sorted(daily["Site Name"].unique())
has_mv_stations = set()
if len(mv) > 0:
    has_mv_stations = set(mv["Site Name"].unique())

for station in stations:
    sdf = daily[daily["Site Name"] == station].copy()
    has_minmax = station in has_mv_stations
    has_humidity = station in has_mv_stations
    windows = define_windows(station)

    season_years = sorted(sdf["Season_Year"].unique())
    for sy in season_years:
        sydf = sdf[sdf["Season_Year"] == sy]
        row = {"Site Name": station, "Season_Year": sy}

        for wname, (sm, sd, em, ed) in windows.items():
            # Filter to window dates
            mask = pd.Series(False, index=sydf.index)
            for _, r in sydf.iterrows():
                m, d = r["Date"].month, r["Date"].day
                if (m > sm or (m == sm and d >= sd)) and (m < em or (m == em and d <= ed)):
                    mask[r.name] = True

            wdf = sydf[mask]
            if len(wdf) < 10:
                continue

            feats = compute_features_for_window(
                wdf, has_minmax=has_minmax, has_humidity=has_humidity
            )
            for fname, fval in feats.items():
                row[f"{wname}_{fname}"] = fval

        if len(row) > 2:  # has at least some features
            records.append(row)
            audit.append({
                "Site Name": station,
                "Season_Year": sy,
                "n_windows": sum(1 for k in row if k not in ("Site Name", "Season_Year")),
                "has_minmax": has_minmax,
                "has_humidity": has_humidity,
            })

    print(f"  {station}: {len([r for r in records if r['Site Name'] == station])} "
          f"season-years  {'(+minmax/humidity)' if has_minmax else '(JMA mean only)'}")

# ---------------------------------------------------------------------------
# 4.  Save
# ---------------------------------------------------------------------------
features = pd.DataFrame(records)
features = features.sort_values(["Site Name", "Season_Year"]).reset_index(drop=True)

# Join phenology data
pheno_slim = pheno[["Site Name", "Year", "First_DOY", "Full_DOY", "Duration_Days",
                     "Main_Analysis_Eligible"]].copy()
pheno_slim = pheno_slim.rename(columns={"Year": "Season_Year"})
features = features.merge(pheno_slim, on=["Site Name", "Season_Year"], how="left")

out = ROOT / "data/temp_distribution_features.csv"
features.to_csv(out, index=False)
print(f"\nSaved {len(features)} station-years × {features.shape[1]} columns to {out.name}")

audit_df = pd.DataFrame(audit)
audit_out = ROOT / "data/temp_distribution_feature_audit.csv"
audit_df.to_csv(audit_out, index=False)
print(f"Saved audit to {audit_out.name}")

# Quick summary
print(f"\n--- Feature summary ---")
print(f"Stations: {features['Site Name'].nunique()}")
print(f"Season-years: {len(features)}")
print(f"Columns: {features.shape[1]}")
print(f"Stations with minmax: {audit_df[audit_df['has_minmax']]['Site Name'].nunique()}")
n_with_bloom = features["First_DOY"].notna().sum()
print(f"Rows with bloom data: {n_with_bloom}")
