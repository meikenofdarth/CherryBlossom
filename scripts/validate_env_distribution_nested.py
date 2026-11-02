"""Nested rolling-origin test of environmental/distribution features.

Select a single candidate feature inside each training window, then evaluate
it on the next non-overlapping period. Candidate families are drawn from the
pre-bloom feature table and cover temperature shape, extremes, humidity,
pressure and sunshine. All candidates and the baseline use the same complete
station-years (the current multivariable extract's common coverage).

Open-Meteo non-mean variables are not validated against JMA: this tests their
predictive value as grid products, not their accuracy as local observations.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
FEATURES = ROOT / "data/temp_distribution_features.csv"
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
STATIONS = ROOT / "data/jma_daily_station_ids.csv"
OUT_PRED = ROOT / "data/env_dist_nested_predictions.csv"
OUT_SCORE = ROOT / "data/env_dist_nested_scores.csv"
OUT_SUMMARY = ROOT / "data/env_dist_nested_summary.csv"

# Small, biologically motivated candidate set. Temperature thresholds are
# restricted to freeze exposure and moderate warmth; no broad threshold sweep.
CANDIDATES = {
    "JMA daily-mean shape": [
        "pre_bloom_T_std", "pre_bloom_dT_mean", "pre_bloom_n_below_0",
        "pre_bloom_n_above_15", "pre_bloom_max_warm_spell",
        "pre_bloom_max_cold_spell",
    ],
    "Open-Meteo thermal extremes": [
        "pre_bloom_DTR_mean", "pre_bloom_Tmin_mean", "pre_bloom_Tmax_mean",
        "pre_bloom_n_frost_min",
    ],
    "Open-Meteo atmosphere": [
        "pre_bloom_humidity_mean", "pre_bloom_pressure_mean",
        "pre_bloom_sunshine_mean", "pre_bloom_precip_total",
        "pre_bloom_wet_days",
    ],
}
FEATURES_ALL = [f for group in CANDIDATES.values() for f in group]
CONFIGS = [("Baseline", None)] + [(f, f) for f in FEATURES_ALL]
SPLITS = [
    (1980, 1981, 1990, 1970, 1971, 1980),
    (1990, 1991, 2005, 1980, 1981, 1990),
    (2005, 2006, 2024, 1990, 1991, 2005),
]
MIN_COVERAGE = 0.95
MIN_TRAIN = 15
MIN_EVAL = 8
N_BOOT = 2000


def load_data():
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date", "Temp"])
    stations = set(pd.read_csv(STATIONS)["Site Name"])
    rows = []
    for site, sdf in daily[daily["Site Name"].isin(stations)].groupby("Site Name"):
        series = sdf.set_index("Date")["Temp"]
        for year in range(1954, 2025):
            dates = pd.date_range(f"{year-1}-11-01", f"{year}-05-31", freq="D")
            t = series.reindex(dates).to_numpy(dtype=float)
            if np.isfinite(t).mean() < MIN_COVERAGE:
                continue
            feb_mar = (dates.year == year) & np.isin(dates.month, [2, 3])
            rows.append({"Site Name": site, "Season_Year": year,
                         "feb_mar_temp": float(np.nanmean(t[feb_mar]))})
    ph = pd.read_csv(PHENOLOGY).rename(columns={"Year": "Season_Year"})
    ph = ph[["Site Name", "Season_Year", "First_DOY", "Full_DOY",
             "Main_Analysis_Eligible"]]
    features = pd.read_csv(FEATURES)
    existing_feature_cols = [f for f in FEATURES_ALL if f in features.columns]
    features = features[["Site Name", "Season_Year"] + existing_feature_cols]

    # Precipitation was present in the multivariable daily file but had not
    # been summarized in the original feature table. Use the same station
    # climatological first-bloom endpoint and a 31-day pre-bloom window.
    climatology = pd.read_csv(PHENOLOGY)
    climatology["Year"] = pd.to_numeric(climatology["Year"], errors="coerce")
    climatology = climatology[climatology["Year"].between(1954, 1990)]
    med_doy = climatology.groupby("Site Name")["First_DOY"].median().to_dict()
    om = pd.read_csv(ROOT / "data/openmeteo_multivar_nov_may.csv",
                     usecols=["Site Name", "Date", "Precip_mm"])
    om["Date"] = pd.to_datetime(om["Date"], errors="coerce")
    om["Precip_mm"] = pd.to_numeric(om["Precip_mm"], errors="coerce")
    om["Season_Year"] = om["Date"].dt.year
    precip_rows = []
    for (site, year), sdf in om.groupby(["Site Name", "Season_Year"]):
        doy = med_doy.get(site)
        if pd.isna(doy):
            continue
        end = pd.Timestamp(int(year), 1, 1) + pd.Timedelta(days=int(doy) - 1)
        start = end - pd.Timedelta(days=30)
        window = sdf[sdf["Date"].between(start, end)]
        nvalid = window["Precip_mm"].notna().sum()
        if nvalid < 28:
            continue
        precip_rows.append({
            "Site Name": site, "Season_Year": int(year),
            "pre_bloom_precip_total": window["Precip_mm"].sum(),
            "pre_bloom_wet_days": int((window["Precip_mm"] >= 1.0).sum()),
        })
    precip = pd.DataFrame(precip_rows)
    features = features.merge(precip, on=["Site Name", "Season_Year"], how="left")
    data = pd.DataFrame(rows).merge(ph, on=["Site Name", "Season_Year"])
    data = data.merge(features, on=["Site Name", "Season_Year"], how="left")
    data = data[data["Main_Analysis_Eligible"].fillna(False).astype(bool)]
    data = data.dropna(subset=["feb_mar_temp"] + FEATURES_ALL)
    return data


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
        pred = fit_predict(train, test, ycol, feature)
        for (_, row), p in zip(test.iterrows(), pred):
            rows.append({"Site Name": site, "Season_Year": int(row.Season_Year),
                         "stage": stage, "actual_doy": float(row[ycol]),
                         "predicted_doy": float(p), "error": float(p-row[ycol])})
    return pd.DataFrame(rows)


def station_median_rmse(pred):
    if pred.empty:
        return np.inf
    r = pred.groupby("Site Name").apply(
        lambda x: np.sqrt(np.mean(x.error.to_numpy() ** 2)), include_groups=False)
    return float(r.median())


def main():
    data = load_data()
    print(f"Common Open-Meteo feature panel: {len(data)} station-years, "
          f"{data['Site Name'].nunique()} stations")
    all_predictions, scores = [], []
    for stage in ["first", "full"]:
        for cutoff, test_start, test_end, inner_cut, inner_start, inner_end in SPLITS:
            inner_scores = {}
            for name, feature in CONFIGS:
                p = evaluate(data, stage, inner_cut, inner_start, inner_end, feature)
                inner_scores[name] = station_median_rmse(p)
            selected = min(inner_scores, key=inner_scores.get)
            feature = dict(CONFIGS)[selected]
            base = evaluate(data, stage, cutoff, test_start, test_end, None)
            model = evaluate(data, stage, cutoff, test_start, test_end, feature)
            base = base.rename(columns={"predicted_doy": "baseline_doy", "error": "baseline_error"})
            model = model.rename(columns={"predicted_doy": "model_doy", "error": "model_error"})
            paired = base.merge(model, on=["Site Name", "Season_Year", "stage", "actual_doy"])
            paired["selected_feature"] = selected
            paired["outer_train_end"] = cutoff
            all_predictions.append(paired)
            sta = paired.groupby("Site Name").agg(
                baseline_rmse=("baseline_error", lambda x: np.sqrt(np.mean(x.to_numpy() ** 2))),
                model_rmse=("model_error", lambda x: np.sqrt(np.mean(x.to_numpy() ** 2))),
            )
            delta = (sta.model_rmse - sta.baseline_rmse).to_numpy()
            rng = np.random.default_rng(7300 + cutoff + (stage == "full"))
            boot = np.array([np.median(rng.choice(delta, len(delta), replace=True))
                             for _ in range(N_BOOT)])
            scores.append({
                "stage": stage, "outer_train_end": cutoff,
                "test_start": test_start, "test_end": test_end,
                "selected_feature": selected,
                "selected_inner_median_rmse": inner_scores[selected],
                "baseline_median_station_rmse": float(sta.baseline_rmse.median()),
                "selected_median_station_rmse": float(sta.model_rmse.median()),
                "median_station_rmse_diff": float(np.median(delta)),
                "diff_ci_2_5": float(np.percentile(boot, 2.5)),
                "diff_ci_97_5": float(np.percentile(boot, 97.5)),
                "n_stations": len(sta), "n_station_years": len(paired),
            })
            print(f"{stage:5s}, train<= {cutoff}, test {test_start}-{test_end}: "
                  f"{selected}; {sta.baseline_rmse.median():.2f} -> "
                  f"{sta.model_rmse.median():.2f} days (n={len(sta)})")
    pred = pd.concat(all_predictions, ignore_index=True)
    score = pd.DataFrame(scores)
    pred.to_csv(OUT_PRED, index=False)
    score.to_csv(OUT_SCORE, index=False)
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
