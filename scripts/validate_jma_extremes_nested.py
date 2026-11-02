"""Nested rolling-origin test of JMA-observed Tmax/Tmin features.

Compares the February--March daily-mean baseline with pre-bloom maximum,
minimum, diurnal range, and frost-day features computed from JMA observations.
For a direct source comparison, the same 18-station sample also includes the
corresponding Open-Meteo features. Feature choice is made inside each inner
training window; all candidates use common complete station-years.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
JMA_MEAN = ROOT / "data/jma_daily_nov_may_available.csv"
JMA_EXTREMES = ROOT / "data/jma_daily_extremes.csv"
OPEN_METEO_FEATURES = ROOT / "data/temp_distribution_features.csv"
OUT_PRED = ROOT / "data/jma_extremes_nested_predictions.csv"
OUT_SCORE = ROOT / "data/jma_extremes_nested_scores.csv"
OUT_SUMMARY = ROOT / "data/jma_extremes_nested_summary.csv"

FEATURES = [
    "pre_bloom_Tmax_mean_JMA", "pre_bloom_Tmin_mean_JMA",
    "pre_bloom_DTR_mean_JMA", "pre_bloom_n_frost_min_JMA",
    "pre_bloom_Tmax_mean_OM", "pre_bloom_Tmin_mean_OM",
    "pre_bloom_DTR_mean_OM", "pre_bloom_n_frost_min_OM",
]
CONFIGS = [("Baseline", None)] + [(feature, feature) for feature in FEATURES]
SPLITS = [
    (1980, 1981, 1990, 1970, 1971, 1980),
    (1990, 1991, 2005, 1980, 1981, 1990),
    (2005, 2006, 2024, 1990, 1991, 2005),
]
MIN_COVERAGE = 0.95
MIN_TRAIN = 15
MIN_EVAL = 8
N_BOOT = 2000


def rmse(values):
    return float(np.sqrt(np.mean(np.asarray(values, dtype=float) ** 2)))


def station_median_rmse(pred):
    if pred.empty:
        return np.inf
    station_rmse = pred.groupby("Site Name")["error"].apply(rmse)
    return float(station_rmse.median())


def build_jma_extreme_features(pheno, sites):
    ph = pheno[pheno["Year"].between(1954, 1990)]
    med_doy = ph.groupby("Site Name")["First_DOY"].median().to_dict()
    daily = pd.read_csv(JMA_EXTREMES, usecols=[
        "Site Name", "Date", "Temp_Max_JMA", "Temp_Min_JMA"
    ])
    daily["Date"] = pd.to_datetime(daily["Date"], errors="coerce")
    for col in ["Temp_Max_JMA", "Temp_Min_JMA"]:
        daily[col] = pd.to_numeric(daily[col], errors="coerce")
    daily = daily[daily["Site Name"].isin(sites)].dropna(subset=["Date"])
    lookup = {site: group.set_index("Date") for site, group in daily.groupby("Site Name")}
    rows = []
    for site in sorted(sites):
        doy = med_doy.get(site)
        if pd.isna(doy) or site not in lookup:
            continue
        series = lookup[site]
        for year in range(1954, 2025):
            end = pd.Timestamp(year, 1, 1) + pd.Timedelta(days=int(doy) - 1)
            dates = pd.date_range(end - pd.Timedelta(days=30), end, freq="D")
            w = series.reindex(dates)
            tmax, tmin = w["Temp_Max_JMA"], w["Temp_Min_JMA"]
            pair = w[["Temp_Max_JMA", "Temp_Min_JMA"]].dropna()
            rows.append({
                "Site Name": site, "Season_Year": year,
                "pre_bloom_Tmax_mean_JMA": tmax.mean() if tmax.notna().sum() >= 28 else np.nan,
                "pre_bloom_Tmin_mean_JMA": tmin.mean() if tmin.notna().sum() >= 28 else np.nan,
                "pre_bloom_DTR_mean_JMA": (pair.Temp_Max_JMA - pair.Temp_Min_JMA).mean()
                    if len(pair) >= 28 else np.nan,
                "pre_bloom_n_frost_min_JMA": int((tmin.dropna() < 0).sum())
                    if tmin.notna().sum() >= 28 else np.nan,
            })
    return pd.DataFrame(rows)


def build_common_panel():
    pheno = pd.read_csv(PHENOLOGY)
    pheno["Year"] = pd.to_numeric(pheno["Year"], errors="coerce")
    pheno["First_DOY"] = pd.to_numeric(pheno["First_DOY"], errors="coerce")
    pheno["Full_DOY"] = pd.to_numeric(pheno["Full_DOY"], errors="coerce")
    pheno["Season_Year"] = pheno["Year"]

    # Same 95%-coverage station-season and February--March baseline rule as
    # validate_env_distribution_nested.py.
    daily = pd.read_csv(JMA_MEAN, usecols=["Site Name", "Date", "Temp"])
    daily["Date"] = pd.to_datetime(daily["Date"], errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date"])
    baseline_rows = []
    for site, sdf in daily.groupby("Site Name"):
        series = sdf.set_index("Date")["Temp"]
        for year in range(1954, 2025):
            dates = pd.date_range(f"{year-1}-11-01", f"{year}-05-31", freq="D")
            values = series.reindex(dates).to_numpy(dtype=float)
            if np.isfinite(values).mean() < MIN_COVERAGE:
                continue
            feb_mar = (dates.year == year) & np.isin(dates.month, [2, 3])
            baseline_rows.append({
                "Site Name": site, "Season_Year": year,
                "feb_mar_temp": float(np.nanmean(values[feb_mar])),
            })
    baseline = pd.DataFrame(baseline_rows)

    om = pd.read_csv(OPEN_METEO_FEATURES, usecols=[
        "Site Name", "Season_Year", "pre_bloom_Tmax_mean", "pre_bloom_Tmin_mean",
        "pre_bloom_DTR_mean", "pre_bloom_n_frost_min",
    ]).rename(columns={
        "pre_bloom_Tmax_mean": "pre_bloom_Tmax_mean_OM",
        "pre_bloom_Tmin_mean": "pre_bloom_Tmin_mean_OM",
        "pre_bloom_DTR_mean": "pre_bloom_DTR_mean_OM",
        "pre_bloom_n_frost_min": "pre_bloom_n_frost_min_OM",
    })
    sites = sorted(set(om.dropna(subset=FEATURES[4:])["Site Name"]))
    jma_features = build_jma_extreme_features(pheno, sites)
    panel = baseline.merge(pheno[["Site Name", "Season_Year", "First_DOY", "Full_DOY",
                                  "Main_Analysis_Eligible"]],
                           on=["Site Name", "Season_Year"], how="inner")
    panel = panel.merge(om, on=["Site Name", "Season_Year"], how="inner")
    panel = panel.merge(jma_features, on=["Site Name", "Season_Year"], how="inner")
    panel = panel[panel["Main_Analysis_Eligible"].fillna(False).astype(bool)]
    panel = panel.dropna(subset=["feb_mar_temp"] + FEATURES)
    return panel


def fit_predict(train, test, target, feature):
    x_train = [np.ones(len(train)), train.feb_mar_temp.to_numpy(float)]
    x_test = [np.ones(len(test)), test.feb_mar_temp.to_numpy(float)]
    if feature:
        x_train.append(train[feature].to_numpy(float))
        x_test.append(test[feature].to_numpy(float))
    beta = np.linalg.lstsq(np.column_stack(x_train), train[target].to_numpy(float), rcond=None)[0]
    return np.column_stack(x_test) @ beta


def evaluate(data, stage, train_end, eval_start, eval_end, feature):
    ycol = "First_DOY" if stage == "first" else "Full_DOY"
    rows = []
    for site, sdf in data.groupby("Site Name"):
        sdf = sdf[sdf[ycol].notna()]
        train = sdf[sdf.Season_Year <= train_end]
        test = sdf[sdf.Season_Year.between(eval_start, eval_end)]
        if len(train) < MIN_TRAIN or len(test) < MIN_EVAL:
            continue
        predictions = fit_predict(train, test, ycol, feature)
        for (_, row), pred in zip(test.iterrows(), predictions):
            rows.append({"Site Name": site, "Season_Year": int(row.Season_Year),
                         "stage": stage, "actual_doy": float(row[ycol]),
                         "predicted_doy": float(pred), "error": float(pred-row[ycol])})
    return pd.DataFrame(rows)


def main():
    data = build_common_panel()
    print(f"Common source-comparison panel: {len(data)} station-years, "
          f"{data['Site Name'].nunique()} stations")
    scores, predictions = [], []
    for stage in ["first", "full"]:
        for cutoff, test_start, test_end, inner_cut, inner_start, inner_end in SPLITS:
            inner_scores = {}
            for label, feature in CONFIGS:
                pred = evaluate(data, stage, inner_cut, inner_start, inner_end, feature)
                inner_scores[label] = station_median_rmse(pred)
            selected = min(inner_scores, key=inner_scores.get)
            feature = dict(CONFIGS)[selected]
            baseline = evaluate(data, stage, cutoff, test_start, test_end, None)
            model = evaluate(data, stage, cutoff, test_start, test_end, feature)
            baseline = baseline.rename(columns={"predicted_doy": "baseline_doy", "error": "baseline_error"})
            model = model.rename(columns={"predicted_doy": "model_doy", "error": "model_error"})
            paired = baseline.merge(model, on=["Site Name", "Season_Year", "stage", "actual_doy"])
            paired["selected_feature"] = selected
            paired["outer_train_end"] = cutoff
            predictions.append(paired)
            site = paired.groupby("Site Name").agg(
                baseline_rmse=("baseline_error", rmse), model_rmse=("model_error", rmse)
            )
            delta = (site.model_rmse - site.baseline_rmse).to_numpy()
            rng = np.random.default_rng(9300 + cutoff + (stage == "full"))
            boot = np.array([np.median(rng.choice(delta, len(delta), replace=True))
                             for _ in range(N_BOOT)])
            scores.append({
                "stage": stage, "outer_train_end": cutoff,
                "test_start": test_start, "test_end": test_end,
                "selected_feature": selected,
                "selected_inner_median_rmse": inner_scores[selected],
                "baseline_median_station_rmse": float(site.baseline_rmse.median()),
                "selected_median_station_rmse": float(site.model_rmse.median()),
                "median_station_rmse_diff": float(np.median(delta)),
                "diff_ci_2_5": float(np.percentile(boot, 2.5)),
                "diff_ci_97_5": float(np.percentile(boot, 97.5)),
                "n_stations": len(site), "n_station_years": len(paired),
            })
            print(f"{stage:5s} test {test_start}-{test_end}: {selected}; "
                  f"{site.baseline_rmse.median():.2f} -> {site.model_rmse.median():.2f} days")
    score = pd.DataFrame(scores)
    pred = pd.concat(predictions, ignore_index=True)
    score.to_csv(OUT_SCORE, index=False)
    pred.to_csv(OUT_PRED, index=False)
    score.groupby("stage", as_index=False).agg(
        folds=("outer_train_end", "count"),
        median_baseline_rmse=("baseline_median_station_rmse", "median"),
        median_selected_rmse=("selected_median_station_rmse", "median"),
        median_rmse_difference=("median_station_rmse_diff", "median"),
        min_ci_low=("diff_ci_2_5", "min"), max_ci_high=("diff_ci_97_5", "max"),
    ).to_csv(OUT_SUMMARY, index=False)
    print(f"Wrote {OUT_SCORE.name}, {OUT_PRED.name}, {OUT_SUMMARY.name}")


if __name__ == "__main__":
    main()
