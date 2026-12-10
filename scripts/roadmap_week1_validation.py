"""Week 1 validation: Kyoto temperature inference and pooled JMA forecasts.

Run from the repository root:
    python3 scripts/roadmap_week1_validation.py

The script writes compact, reproducible result tables under data/. Kyoto
temperature windows are selected only inside expanding inner validation.
    Station forecasts use rolling origins on common consecutive-year samples and
    compare matched predictions; temporal
block bootstrap intervals resample calendar years, retaining cross-station
dependence within each sampled year.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.stattools import durbin_watson


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUTS = {
    "overlap": DATA / "kyoto_aono_jma_overlap.csv",
    "aono_models": DATA / "kyoto_temperature_robustness.csv",
    "aono_cv": DATA / "kyoto_aono_rolling_cv.csv",
    "jma_window_cv": DATA / "kyoto_jma_nested_window_cv.csv",
    "station_scores": DATA / "jma_rolling_origin_scores.csv",
    "station_predictions": DATA / "jma_rolling_origin_predictions.csv",
}


def read_aono() -> tuple[pd.DataFrame, pd.DataFrame]:
    bloom = pd.read_csv(DATA / "kyoto2010flower.txt", comment="#", sep="\t")
    bloom = bloom.rename(columns={"age_CE": "Year", "DOY": "Aono_DOY"})
    bloom["Year"] = pd.to_numeric(bloom["Year"], errors="coerce")
    bloom["Aono_DOY"] = pd.to_numeric(bloom["Aono_DOY"], errors="coerce")
    bloom = bloom.dropna(subset=["Year", "Aono_DOY"]).copy()
    bloom["Year"] = bloom["Year"].astype(int)

    temp = pd.read_csv(DATA / "kyoto2010temp.txt", comment="#", sep="\t")
    temp = temp.rename(columns={"age_CE": "Year", "tempobs": "Temp_March_Observed"})
    temp["Year"] = pd.to_numeric(temp["Year"], errors="coerce")
    temp["Temp_March_Observed"] = pd.to_numeric(
        temp["Temp_March_Observed"], errors="coerce"
    )
    temp = temp.loc[temp["Temp_March_Observed"] != -999.9].dropna(
        subset=["Year", "Temp_March_Observed"]
    )
    temp["Year"] = temp["Year"].astype(int)
    aono = bloom.merge(
        temp[["Year", "Temp_March_Observed"]], on="Year", how="inner", validate="one_to_one"
    ).sort_values("Year")
    return bloom, aono


def read_jma_kyoto_overlap(aono_bloom: pd.DataFrame) -> pd.DataFrame:
    wide = pd.read_csv(DATA / "JMA-kaggle_dataest" / "sakura_full_bloom_dates.csv")
    kyoto = wide.loc[wide["Site Name"].astype(str).str.strip().eq("Kyoto")]
    if len(kyoto) != 1:
        raise ValueError(f"Expected one Kyoto row in JMA phenology file, found {len(kyoto)}")
    row = kyoto.iloc[0]
    records = []
    for column in wide.columns:
        try:
            year = int(column)
        except (TypeError, ValueError):
            continue
        date = pd.to_datetime(row[column], errors="coerce")
        if pd.isna(date):
            continue
        normalized_doy = pd.Timestamp(year=2001, month=date.month, day=date.day).dayofyear
        records.append({
            "Year": year,
            "JMA_Full_Bloom_Date": date.strftime("%Y-%m-%d"),
            "JMA_Month_Day": date.strftime("%m-%d"),
            "JMA_Normalized_DOY": normalized_doy,
        })
    jma = pd.DataFrame(records)
    merged = aono_bloom[["Year", "Aono_DOY", "MDD", "source"]].merge(
        jma, on="Year", how="inner", validate="one_to_one"
    )
    merged["DOY_Difference_Aono_minus_JMA"] = (
        merged["Aono_DOY"] - merged["JMA_Normalized_DOY"]
    )
    merged["Exact_Normalized_DOY_Match"] = merged["DOY_Difference_Aono_minus_JMA"].eq(0)
    return merged.sort_values("Year")


def add_intercept(values: pd.DataFrame | np.ndarray) -> np.ndarray:
    return sm.add_constant(np.asarray(values, dtype=float), has_constant="add")


def fit_model(y: np.ndarray, x: np.ndarray, hac_lags: int | None = None):
    model = sm.OLS(np.asarray(y, dtype=float), add_intercept(x)).fit()
    if hac_lags is not None:
        return model.get_robustcov_results(cov_type="HAC", maxlags=hac_lags)
    return model


def kyoto_model_summary(aono: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    years = aono["Year"].to_numpy(dtype=float)
    temp = aono["Temp_March_Observed"].to_numpy(dtype=float)
    doy = aono["Aono_DOY"].to_numpy(dtype=float)
    year_center = years - years.mean()

    def add_result(name: str, y: np.ndarray, x: np.ndarray, slope_index: int,
                   lags: int | None, years_used: np.ndarray, formula: str):
        result = fit_model(y, x, lags)
        ci = np.asarray(result.conf_int())[slope_index]
        params = np.asarray(result.params)
        residuals = np.asarray(result.resid)
        residual_by_year = dict(zip(np.asarray(years_used, dtype=int), residuals))
        adjacent_residual_pairs = [
            (residual_by_year[year - 1], residual_by_year[year])
            for year in residual_by_year if year - 1 in residual_by_year
        ]
        lag1 = (float(np.corrcoef(np.asarray(adjacent_residual_pairs).T)[0, 1])
                if len(adjacent_residual_pairs) >= 3 else np.nan)
        rows.append({
            "Model": name,
            "Formula": formula,
            "N": len(y),
            "Year_Start": int(np.min(years_used)),
            "Year_End": int(np.max(years_used)),
            "Temperature_Slope_Days_Per_C": params[slope_index],
            "Temperature_CI_Lower": ci[0],
            "Temperature_CI_Upper": ci[1],
            "R2": float(result.rsquared),
            "Durbin_Watson": float(durbin_watson(residuals)),
            "Adjacent_Year_Residual_Pairs": len(adjacent_residual_pairs),
            "Adjacent_Year_Residual_Lag1": lag1,
            "HAC_Lags": lags if lags is not None else 0,
            "Uncertainty_Method": (
                "OLS" if lags is None else
                f"HAC by observed-row order (lag {lags}); sensitivity only for gappy series"
            ),
        })

    add_result("OLS March only", doy, temp[:, None], 1, None, years,
               "Aono_DOY ~ Temp_March_Observed")
    for lag in (1, 3, 5):
        add_result(f"HAC March only (lag {lag})", doy, temp[:, None], 1, lag, years,
                   "Aono_DOY ~ Temp_March_Observed")
    add_result("HAC March + centered year (lag 3)", doy,
               np.column_stack([temp, year_center]), 1, 3, years,
               "Aono_DOY ~ Temp_March_Observed + centered_Year")

    consecutive = np.diff(years) == 1
    diff_doy = np.diff(doy)[consecutive]
    diff_temp = np.diff(temp)[consecutive]
    diff_years = years[1:][consecutive]
    add_result("HAC first differences (lag 3)", diff_doy, diff_temp[:, None], 1, 3,
               diff_years, "Delta_Aono_DOY ~ Delta_Temp_March_Observed")
    rows.extend(calendar_block_bootstrap_slopes(aono))
    return pd.DataFrame(rows)


def calendar_block_bootstrap_slopes(aono: pd.DataFrame, n_boot: int = 2000) -> list[dict]:
    """Resample contiguous calendar blocks while retaining missing-year gaps."""
    data = aono.sort_values("Year").reset_index(drop=True)
    years = data["Year"].to_numpy(dtype=int)
    data["Year_Centered"] = data["Year"] - data["Year"].mean()
    span_years = int(years.max() - years.min() + 1)
    year_rows = {year: data.index[data["Year"].eq(year)].to_list()
                 for year in range(int(years.min()), int(years.max()) + 1)}
    rng = np.random.default_rng(20261004)
    specifications = [
        ("March only", ["Temp_March_Observed"], 1),
        ("March + centered year", ["Temp_March_Observed", "Year_Centered"], 1),
    ]
    output = []
    for block_years in (5, 10):
        for model_name, columns, slope_index in specifications:
            estimates = []
            for _ in range(n_boot):
                selected_rows: list[int] = []
                while len(selected_rows) < len(data):
                    start = int(rng.integers(span_years))
                    for offset in range(min(block_years, span_years)):
                        sampled_year = int(years.min()) + ((start + offset) % span_years)
                        selected_rows.extend(year_rows[sampled_year])
                sample = data.iloc[selected_rows[:len(data)]].copy()
                sample["Year_Centered"] = sample["Year"] - data["Year"].mean()
                x = sample[columns].to_numpy(dtype=float)
                result = sm.OLS(sample["Aono_DOY"].to_numpy(dtype=float), add_intercept(x)).fit()
                estimates.append(float(np.asarray(result.params)[slope_index]))
            point = sm.OLS(data["Aono_DOY"], add_intercept(
                data[columns].to_numpy(dtype=float)
            )).fit()
            estimate = float(np.asarray(point.params)[slope_index])
            output.append({
                "Model": f"Calendar block bootstrap {block_years}y: {model_name}",
                "Formula": "Aono_DOY ~ Temp_March_Observed" +
                          (" + centered_Year" if len(columns) == 2 else ""),
                "N": len(data), "Year_Start": int(years.min()), "Year_End": int(years.max()),
                "Temperature_Slope_Days_Per_C": estimate,
                "Temperature_CI_Lower": float(np.quantile(estimates, 0.025)),
                "Temperature_CI_Upper": float(np.quantile(estimates, 0.975)),
                "R2": float(point.rsquared),
                "Durbin_Watson": float(durbin_watson(point.resid)),
                "Adjacent_Year_Residual_Pairs": np.nan,
                "Adjacent_Year_Residual_Lag1": np.nan,
                "HAC_Lags": 0,
                "Uncertainty_Method": f"circular {block_years}-calendar-year block bootstrap; {n_boot} draws",
            })
    return output


def expanding_aono_cv(aono: pd.DataFrame, minimum_train: int = 30) -> pd.DataFrame:
    rows = []
    data = aono.sort_values("Year").reset_index(drop=True)
    for i in range(minimum_train, len(data)):
        train, test = data.iloc[:i], data.iloc[[i]]
        x_train_t = train[["Temp_March_Observed"]].to_numpy()
        x_test_t = test[["Temp_March_Observed"]].to_numpy()
        models = {
            "March only": (x_train_t, x_test_t),
            "March + centered year": (
                np.column_stack([train["Temp_March_Observed"],
                                 train["Year"] - train["Year"].mean()]),
                np.array([[test["Temp_March_Observed"].iloc[0],
                           test["Year"].iloc[0] - train["Year"].mean()]]),
            ),
        }
        for name, (xtr, xte) in models.items():
            model = sm.OLS(train["Aono_DOY"], add_intercept(xtr)).fit()
            pred = (add_intercept(xte) @ np.asarray(model.params)).item()
            rows.append({"Year": int(test["Year"].iloc[0]), "Model": name,
                         "Observed_DOY": float(test["Aono_DOY"].iloc[0]),
                         "Predicted_DOY": pred, "Train_N": len(train),
                         "Training_Mean_DOY": float(train["Aono_DOY"].mean()),
                         "Train_End_Year": int(train["Year"].max())})
    return pd.DataFrame(rows)


def kyoto_daily_window_features() -> pd.DataFrame:
    daily = pd.concat([
        pd.read_csv(DATA / "jma_daily_observed_streaming.csv", parse_dates=["Date"]),
        pd.read_csv(DATA / "jma_daily_seasonal_extension.csv", parse_dates=["Date"]),
    ], ignore_index=True).drop_duplicates(subset=["Site Name", "Date"])
    daily = daily.loc[daily["Site Name"].astype(str).str.strip().eq("Kyoto")].copy()
    daily["Season_Year"] = daily["Date"].dt.year + daily["Date"].dt.month.isin([11, 12]).astype(int)
    daily["Month"] = daily["Date"].dt.month
    definitions = {
        "February": {2},
        "March": {3},
        "February-March": {2, 3},
        "January-March": {1, 2, 3},
        "December-March": {12, 1, 2, 3},
        "November-March": {11, 12, 1, 2, 3},
        "February-April": {2, 3, 4},
    }
    rows = []
    for window, months in definitions.items():
        subset = daily.loc[daily["Month"].isin(months)]
        grouped = subset.groupby("Season_Year")["Temp"].agg(["mean", "count"])
        for year, record in grouped.iterrows():
            rows.append({"Year": int(year), "Window": window,
                         "Temperature": float(record["mean"]),
                         "Daily_Observations": int(record["count"])})
    return pd.DataFrame(rows)


def nested_kyoto_window_cv(minimum_train: int = 25, minimum_inner_train: int = 20):
    pheno = pd.read_csv(DATA / "station_year_phenology.csv")
    kyoto = pheno.loc[pheno["Site Name"].astype(str).str.strip().eq("Kyoto"),
                      ["Year", "Full_DOY"]].dropna()
    features = kyoto_daily_window_features()
    wide = features.pivot(index="Year", columns="Window", values="Temperature")
    joined = kyoto.merge(wide, on="Year", how="inner").sort_values("Year").reset_index(drop=True)
    windows = list(wide.columns)
    rows = []

    def predict(train: pd.DataFrame, test: pd.DataFrame, window: str) -> float:
        x_train = train[[window]].to_numpy()
        x_test = test[[window]].to_numpy()
        model = sm.OLS(train["Full_DOY"], add_intercept(x_train)).fit()
        return (add_intercept(x_test) @ np.asarray(model.params)).item()

    for i in range(minimum_train, len(joined)):
        outer_train, outer_test = joined.iloc[:i], joined.iloc[[i]]
        inner_errors: dict[str, list[float]] = {window: [] for window in windows}
        for j in range(minimum_inner_train, len(outer_train)):
            inner_train = outer_train.iloc[:j]
            inner_test = outer_train.iloc[[j]]
            for window in windows:
                inner_errors[window].append(
                    (float(inner_test["Full_DOY"].iloc[0]) -
                     predict(inner_train, inner_test, window)) ** 2
                )
        mean_inner_mse = {w: float(np.mean(e)) for w, e in inner_errors.items() if e}
        selected = min(mean_inner_mse, key=mean_inner_mse.get)
        selected_prediction = predict(outer_train, outer_test, selected)
        march_prediction = predict(outer_train, outer_test, "March")
        febmar_prediction = predict(outer_train, outer_test, "February-March")
        rows.append({
            "Year": int(outer_test["Year"].iloc[0]),
            "Observed_Full_DOY": float(outer_test["Full_DOY"].iloc[0]),
            "Selected_Window": selected,
            "Selected_Window_Inner_RMSE": float(np.sqrt(mean_inner_mse[selected])),
            "Selected_Window_Prediction": selected_prediction,
            "March_Prediction": march_prediction,
            "February_March_Prediction": febmar_prediction,
            "Training_Mean_DOY": float(outer_train["Full_DOY"].mean()),
            "Training_N": len(outer_train),
        })
    return pd.DataFrame(rows)


def rolling_station_predictions(minimum_train: int = 20) -> pd.DataFrame:
    data = pd.read_csv(DATA / "station_year_weather_jma.csv")
    data = data.loc[data["Main_Analysis_Eligible"].astype(bool)].copy()
    outputs = []
    stages = [("First bloom", "First_DOY"), ("Full bloom", "Full_DOY")]
    model_names = ["Temperature only", "Trend only", "Trend + temperature",
                   "AR(1) + trend + temperature"]
    for (site, _species), station_group in data.groupby(["Site Name", "Species"], sort=True):
        for stage, outcome in stages:
            group = station_group[["Year", outcome, "Feb_Mar_Temp"]].dropna().sort_values("Year")
            group = group.rename(columns={outcome: "Observed_DOY"}).reset_index(drop=True)
            group["Previous_DOY"] = group["Observed_DOY"].shift(1)
            group["Previous_Year"] = group["Year"].shift(1)
            group["Consecutive_Previous"] = (
                group["Previous_Year"].notna() & (group["Year"] - group["Previous_Year"] == 1)
            )
            # Use identical target and training rows for direct and lagged models.
            group = group.loc[group["Consecutive_Previous"]].reset_index(drop=True)
            for i in range(minimum_train, len(group)):
                train = group.iloc[:i]
                test = group.iloc[[i]]
                test_year = float(test["Year"].iloc[0])
                train_year_origin = float(train["Year"].mean())
                y_train = train["Observed_DOY"].to_numpy(dtype=float)
                y_test = float(test["Observed_DOY"].iloc[0])
                t_train = train["Feb_Mar_Temp"].to_numpy(dtype=float)
                t_test = float(test["Feb_Mar_Temp"].iloc[0])
                year_train = train["Year"].to_numpy(dtype=float) - train_year_origin
                year_test = test_year - train_year_origin
                designs = {
                    "Temperature only": (t_train[:, None], np.array([[t_test]])),
                    "Trend only": (year_train[:, None], np.array([[year_test]])),
                    "Trend + temperature": (
                        np.column_stack([t_train, year_train]), np.array([[t_test, year_test]])
                    ),
                }
                for name, (x_train, x_test) in designs.items():
                    model = sm.OLS(y_train, add_intercept(x_train)).fit()
                    pred = (add_intercept(x_test) @ np.asarray(model.params)).item()
                    outputs.append({"Station": site, "Bloom_Stage": stage, "Year": int(test_year),
                                    "Model": name, "Observed_DOY": y_test,
                                    "Predicted_DOY": pred, "Training_N": len(train),
                                    "Training_End_Year": int(train["Year"].max()),
                                    "Previous_Year_Observed": bool(test["Consecutive_Previous"].iloc[0])})

                if bool(test["Consecutive_Previous"].iloc[0]):
                    ar_train = train.loc[train["Consecutive_Previous"]].copy()
                    if len(ar_train) >= minimum_train:
                        x_train = np.column_stack([
                            ar_train["Previous_DOY"], ar_train["Feb_Mar_Temp"],
                            ar_train["Year"] - train_year_origin,
                        ])
                        x_test = np.array([[
                            float(test["Previous_DOY"].iloc[0]), t_test, year_test,
                        ]])
                        model = sm.OLS(ar_train["Observed_DOY"], add_intercept(x_train)).fit()
                        pred = (add_intercept(x_test) @ np.asarray(model.params)).item()
                        outputs.append({"Station": site, "Bloom_Stage": stage, "Year": int(test_year),
                                        "Model": model_names[3], "Observed_DOY": y_test,
                                        "Predicted_DOY": pred, "Training_N": len(ar_train),
                                        "Training_End_Year": int(train["Year"].max()),
                                        "Previous_Year_Observed": True})
    return pd.DataFrame(outputs)


def circular_block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    indices: list[int] = []
    while len(indices) < n:
        start = int(rng.integers(0, n))
        indices.extend(((start + np.arange(block)) % n).tolist())
    return np.asarray(indices[:n], dtype=int)


def summarize_station_predictions(predictions: pd.DataFrame, n_boot: int = 2000,
                                   block_length: int = 5) -> pd.DataFrame:
    # Compare each model to temperature alone on identical station-stage-years.
    base = predictions.loc[predictions["Model"].eq("Temperature only"),
                           ["Station", "Bloom_Stage", "Year", "Observed_DOY", "Predicted_DOY"]]
    base = base.rename(columns={"Predicted_DOY": "Prediction_Temperature_only"})
    rows = []
    rng = np.random.default_rng(20261004)
    candidates = ["Trend only", "Trend + temperature", "AR(1) + trend + temperature"]
    for candidate in candidates:
        cand = predictions.loc[predictions["Model"].eq(candidate),
                               ["Station", "Bloom_Stage", "Year", "Observed_DOY", "Predicted_DOY"]]
        cand = cand.rename(columns={"Observed_DOY": "Candidate_Observed",
                                    "Predicted_DOY": "Prediction_Candidate"})
        paired = base.merge(cand, on=["Station", "Bloom_Stage", "Year"], how="inner")
        paired = paired.loc[paired["Observed_DOY"].eq(paired["Candidate_Observed"])].copy()
        paired["Base_Sq_Error"] = (paired["Observed_DOY"] - paired["Prediction_Temperature_only"]) ** 2
        paired["Candidate_Sq_Error"] = (paired["Observed_DOY"] - paired["Prediction_Candidate"]) ** 2
        annual = paired.groupby("Year")[["Base_Sq_Error", "Candidate_Sq_Error"]].mean().sort_index()
        if annual.empty:
            continue
        base_rmse = float(np.sqrt(annual["Base_Sq_Error"].mean()))
        candidate_rmse = float(np.sqrt(annual["Candidate_Sq_Error"].mean()))
        bootstrap_delta = np.empty(n_boot)
        values = annual.to_numpy()
        for b in range(n_boot):
            sample = values[circular_block_indices(len(values), min(block_length, len(values)), rng)]
            bootstrap_delta[b] = np.sqrt(sample[:, 1].mean()) - np.sqrt(sample[:, 0].mean())
        rows.append({
            "Comparison": f"{candidate} minus Temperature only",
            "Paired_Station_Stage_Years": len(paired),
            "Validation_Years": len(annual),
            "Station_Stage_Pairs": paired[["Station", "Bloom_Stage"]].drop_duplicates().shape[0],
            "Temperature_Only_Equal_Year_RMSE_Days": base_rmse,
            "Candidate_Equal_Year_RMSE_Days": candidate_rmse,
            "RMSE_Difference_Days": candidate_rmse - base_rmse,
            "Block_Bootstrap_95CI_Lower": float(np.quantile(bootstrap_delta, 0.025)),
            "Block_Bootstrap_95CI_Upper": float(np.quantile(bootstrap_delta, 0.975)),
            "Bootstrap_Block_Length_Years": min(block_length, len(annual)),
            "Bootstrap_Replicates": n_boot,
        })
    return pd.DataFrame(rows)


def main():
    bloom, aono = read_aono()
    overlap = read_jma_kyoto_overlap(bloom)
    overlap.to_csv(OUTPUTS["overlap"], index=False)

    model_summary = kyoto_model_summary(aono)
    model_summary.to_csv(OUTPUTS["aono_models"], index=False)
    aono_cv = expanding_aono_cv(aono)
    aono_cv.to_csv(OUTPUTS["aono_cv"], index=False)

    jma_window_cv = nested_kyoto_window_cv()
    jma_window_cv.to_csv(OUTPUTS["jma_window_cv"], index=False)

    station_predictions = rolling_station_predictions()
    station_predictions.to_csv(OUTPUTS["station_predictions"], index=False)
    station_scores = summarize_station_predictions(station_predictions)
    station_scores.to_csv(OUTPUTS["station_scores"], index=False)

    exact = int(overlap["Exact_Normalized_DOY_Match"].sum())
    print(f"Aono/JMA Kyoto overlap: {len(overlap)} non-missing years, "
          f"{overlap['Year'].min()}--{overlap['Year'].max()}, "
          f"{exact} exact normalized-date matches, "
          f"mean absolute difference="
          f"{overlap['DOY_Difference_Aono_minus_JMA'].abs().mean():.2f} days")
    print("Aono observed-temperature model summaries:")
    print(model_summary.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("Aono expanding-origin prediction RMSE:")
    for name, group in aono_cv.groupby("Model"):
        errors = group["Observed_DOY"] - group["Predicted_DOY"]
        rmse = np.sqrt(np.mean(errors ** 2))
        cv_r2 = 1 - np.sum(errors ** 2) / np.sum(
            (group["Observed_DOY"] - group["Training_Mean_DOY"]) ** 2
        )
        print(f"  {name}: n={len(group)}, RMSE={rmse:.3f} days, CV R2={cv_r2:.3f}")
    print("Nested Kyoto temperature-window selection:")
    for name, group in jma_window_cv.groupby("Selected_Window"):
        print(f"  {name}: selected {len(group)} of {len(jma_window_cv)} outer years")
    for model, column in [("Nested-selected", "Selected_Window_Prediction"),
                          ("Fixed March", "March_Prediction"),
                          ("Fixed February-March", "February_March_Prediction")]:
        errors = jma_window_cv["Observed_Full_DOY"] - jma_window_cv[column]
        score = np.sqrt(np.mean(errors ** 2))
        cv_r2 = 1 - np.sum(errors ** 2) / np.sum(
            (jma_window_cv["Observed_Full_DOY"] - jma_window_cv["Training_Mean_DOY"]) ** 2
        )
        print(f"  {model} outer RMSE: {score:.3f} days, CV R2={cv_r2:.3f}")
    print("Pooled JMA rolling-origin forecast comparisons (negative RMSE difference favors candidate):")
    print(station_scores.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("Wrote:")
    for output in OUTPUTS.values():
        print(f"  {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
