"""Nested rolling-origin validation for JMA-derived temperature features.

For each bloom stage and outer chronological split, choose among a baseline,
four single-feature extensions, and their joint model using an earlier inner
validation window. Refit the selected model using all outer-training years and
score on later years. All candidates share identical station-years within each
split. This reduces feature-selection leakage from the earlier exploratory
screen; it does not make that screen an independent discovery.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
FEATURES = ROOT / "data/temp_distribution_features.csv"
STATIONS = ROOT / "data/jma_daily_station_ids.csv"
OUT_PRED = ROOT / "data/temp_dist_nested_predictions.csv"
OUT_SCORE = ROOT / "data/temp_dist_nested_scores.csv"
OUT_SUMMARY = ROOT / "data/temp_dist_nested_summary.csv"

FEATURES_JMA = [
    "pre_bloom_T_std",
    "pre_bloom_dT_mean",
    "pre_bloom_n_above_15",
    "pre_bloom_max_warm_spell",
]
CONFIGS = [("Baseline", [])] + [(f"+ {f}", [f]) for f in FEATURES_JMA] + [
    ("Group: JMA distribution", FEATURES_JMA),
]
SPLITS = [
    # (outer training cutoff, outer test start, outer test end,
    #  inner training cutoff, inner validation start, inner validation end)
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
                         "feb_mar_temp": float(np.nanmean(t[feb_mar])),
                         "coverage": float(np.isfinite(t).mean())})

    ph = pd.read_csv(PHENOLOGY)
    ph = ph.rename(columns={"Year": "Season_Year"})
    ph = ph[["Site Name", "Season_Year", "First_DOY", "Full_DOY",
             "Latitude", "Main_Analysis_Eligible"]]
    ft = pd.read_csv(FEATURES)
    ft = ft[["Site Name", "Season_Year"] + FEATURES_JMA]
    data = pd.DataFrame(rows).merge(ph, on=["Site Name", "Season_Year"])
    data = data.merge(ft, on=["Site Name", "Season_Year"], how="left")
    data = data[data["Main_Analysis_Eligible"].fillna(False).astype(bool)]
    # Shared complete-case panel ensures all candidate-vs-baseline comparisons
    # use the same station-years in both inner selection and outer scoring.
    data = data.dropna(subset=["feb_mar_temp"] + FEATURES_JMA)
    return data


def design(frame, features):
    cols = [np.ones(len(frame)), frame["feb_mar_temp"].to_numpy(float)]
    cols.extend(frame[f].to_numpy(float) for f in features)
    return np.column_stack(cols)


def fit_station(train, test, target, features):
    beta = np.linalg.lstsq(design(train, features), train[target].to_numpy(float), rcond=None)[0]
    return design(test, features) @ beta


def evaluate(data, stage, train_end, eval_start, eval_end, features):
    ycol = "First_DOY" if stage == "first" else "Full_DOY"
    rows = []
    for site, sdf in data.groupby("Site Name"):
        sdf = sdf[sdf[ycol].notna()]
        train = sdf[sdf["Season_Year"] <= train_end]
        test = sdf[sdf["Season_Year"].between(eval_start, eval_end)]
        if len(train) < MIN_TRAIN or len(test) < MIN_EVAL:
            continue
        pred = fit_station(train, test, ycol, features)
        for (_, row), p in zip(test.iterrows(), pred):
            rows.append({"Site Name": site, "Season_Year": int(row.Season_Year),
                         "stage": stage, "actual_doy": float(row[ycol]),
                         "predicted_doy": float(p),
                         "error": float(p - row[ycol])})
    return pd.DataFrame(rows)


def median_station_rmse(pred):
    if pred.empty:
        return np.inf
    vals = pred.groupby("Site Name").apply(
        lambda x: np.sqrt(np.mean(x["error"].to_numpy() ** 2)),
        include_groups=False,
    )
    return float(vals.median())


def main():
    data = load_data()
    print(f"Complete-case JMA panel: {len(data)} station-years, "
          f"{data['Site Name'].nunique()} stations")
    predictions, scores = [], []
    for stage in ["first", "full"]:
        for cutoff, test_start, test_end, inner_cut, inner_start, inner_end in SPLITS:
            inner = {}
            for name, features in CONFIGS:
                inner_pred = evaluate(data, stage, inner_cut, inner_start,
                                      inner_end, features)
                inner[name] = median_station_rmse(inner_pred)
            selected = min(inner, key=inner.get)
            selected_features = dict(CONFIGS)[selected]

            base = evaluate(data, stage, cutoff, test_start, test_end, [])
            model = evaluate(data, stage, cutoff, test_start, test_end,
                             selected_features)
            base = base.rename(columns={"predicted_doy": "baseline_doy",
                                        "error": "baseline_error"})
            model = model.rename(columns={"predicted_doy": "model_doy",
                                          "error": "model_error"})
            paired = base.merge(model, on=["Site Name", "Season_Year", "stage", "actual_doy"])
            paired["selected_model"] = selected
            paired["outer_train_end"] = cutoff
            predictions.append(paired)

            station_rows = []
            for site, g in paired.groupby("Site Name"):
                station_rows.append({
                    "Site Name": site,
                    "baseline_rmse": np.sqrt(np.mean(g.baseline_error.to_numpy() ** 2)),
                    "model_rmse": np.sqrt(np.mean(g.model_error.to_numpy() ** 2)),
                    "baseline_mae": np.mean(np.abs(g.baseline_error.to_numpy())),
                    "model_mae": np.mean(np.abs(g.model_error.to_numpy())),
                })
            sr = pd.DataFrame(station_rows)
            diff = (sr.model_rmse - sr.baseline_rmse).to_numpy()
            rng = np.random.default_rng(4100 + cutoff + (stage == "full"))
            boot = np.array([
                np.median(rng.choice(diff, size=len(diff), replace=True))
                for _ in range(N_BOOT)
            ]) if len(diff) else np.array([np.nan])
            scores.append({
                "stage": stage, "outer_train_end": cutoff,
                "test_start": test_start, "test_end": test_end,
                "selected_model": selected,
                "inner_station_median_rmse": inner[selected],
                "baseline_median_station_rmse": float(sr.baseline_rmse.median()),
                "selected_median_station_rmse": float(sr.model_rmse.median()),
                "median_station_rmse_diff": float(np.median(diff)) if len(diff) else np.nan,
                "diff_ci_2_5": float(np.percentile(boot, 2.5)),
                "diff_ci_97_5": float(np.percentile(boot, 97.5)),
                "n_stations": len(sr), "n_station_years": len(paired),
            })
            print(f"{stage:5s} train<= {cutoff}, test {test_start}-{test_end}: "
                  f"{selected}; median RMSE {sr.baseline_rmse.median():.2f} -> "
                  f"{sr.model_rmse.median():.2f} days (n={len(sr)} stations)")

    pred = pd.concat(predictions, ignore_index=True)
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
