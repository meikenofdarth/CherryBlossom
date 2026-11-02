"""Validate Open-Meteo daily Tmax/Tmin against paired JMA observations.

The primary check is the exact 31-day pre-bloom window used by the nested
environmental feature screen. A secondary check summarizes all paired days in
the downloaded November--May months. Bias is defined as JMA minus Open-Meteo.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
JMA = ROOT / "data/jma_daily_extremes.csv"
OPEN_METEO = ROOT / "data/openmeteo_multivar_nov_may.csv"
FEATURES = ROOT / "data/temp_distribution_features.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
OUT_DAILY = ROOT / "data/jma_extremes_daily_validation_by_station.csv"
OUT_FEATURES = ROOT / "data/jma_extremes_prebloom_feature_validation.csv"
OUT_STATION = ROOT / "data/jma_extremes_prebloom_validation_by_station.csv"
OUT_SUMMARY = ROOT / "data/jma_extremes_validation_summary.csv"

VARS = {
    "Tmax": ("Temp_Max_JMA", "Temp_Max"),
    "Tmin": ("Temp_Min_JMA", "Temp_Min"),
}


def metrics(frame, jma_col, om_col):
    pair = frame[[jma_col, om_col]].apply(pd.to_numeric, errors="coerce").dropna()
    if pair.empty:
        return {"n_days": 0, "bias_jma_minus_om_c": np.nan,
                "mae_c": np.nan, "rmse_c": np.nan, "correlation": np.nan}
    delta = pair[jma_col].to_numpy() - pair[om_col].to_numpy()
    corr = pair[jma_col].corr(pair[om_col]) if len(pair) > 1 else np.nan
    return {
        "n_days": len(pair),
        "bias_jma_minus_om_c": float(np.mean(delta)),
        "mae_c": float(np.mean(np.abs(delta))),
        "rmse_c": float(np.sqrt(np.mean(delta ** 2))),
        "correlation": float(corr) if pd.notna(corr) else np.nan,
    }


def main():
    jma = pd.read_csv(JMA)
    om = pd.read_csv(OPEN_METEO, usecols=["Site Name", "Date", "Temp_Max", "Temp_Min"])
    for df in (jma, om):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in [c for c in jma.columns if c.startswith("Temp_")]:
        jma[col] = pd.to_numeric(jma[col], errors="coerce")
    for col in ["Temp_Max", "Temp_Min"]:
        om[col] = pd.to_numeric(om[col], errors="coerce")

    paired = jma.merge(om, on=["Site Name", "Date"], how="inner", validate="one_to_one")
    paired = paired.dropna(subset=["Date"])
    paired["Month"] = paired["Date"].dt.month
    daily_rows = []
    for (site, month), group in paired.groupby(["Site Name", "Month"]):
        for name, (jcol, ocol) in VARS.items():
            daily_rows.append({"Site Name": site, "Month": int(month), "variable": name,
                               **metrics(group, jcol, ocol)})
    daily_metrics = pd.DataFrame(daily_rows)
    daily_metrics.to_csv(OUT_DAILY, index=False)

    # Use exactly the same training-climatology endpoint rule as the feature
    # engineering and nested validation scripts.
    ph = pd.read_csv(PHENOLOGY, usecols=["Site Name", "Year", "First_DOY"])
    ph["Year"] = pd.to_numeric(ph["Year"], errors="coerce")
    training = ph[ph["Year"].between(1954, 1990)]
    med_doy = training.groupby("Site Name")["First_DOY"].median().to_dict()
    feature_table = pd.read_csv(FEATURES, usecols=[
        "Site Name", "Season_Year", "pre_bloom_Tmax_mean", "pre_bloom_Tmin_mean"
    ])
    feature_table = feature_table.dropna(subset=["pre_bloom_Tmax_mean", "pre_bloom_Tmin_mean"])
    feature_table["Season_Year"] = pd.to_numeric(feature_table["Season_Year"], errors="coerce")

    feature_rows = []
    pre_window_daily = []
    daily_cols = ["Temp_Max_JMA", "Temp_Min_JMA", "Temp_Max", "Temp_Min"]
    daily_lookup = {
        key: group.set_index("Date")[daily_cols]
        for key, group in paired.groupby("Site Name")
    }
    for row in feature_table.to_dict("records"):
        site = row["Site Name"]
        year = int(row["Season_Year"])
        if year < 1954 or year > 2024:
            continue
        doy = med_doy.get(site)
        if pd.isna(doy) or site not in daily_lookup:
            continue
        end = pd.Timestamp(year, 1, 1) + pd.Timedelta(days=int(doy) - 1)
        dates = pd.date_range(end - pd.Timedelta(days=30), end, freq="D")
        site_days = daily_lookup[site].reindex(dates)
        pre_window_daily.append(
            site_days.reset_index().assign(**{"Site Name": site, "Season_Year": year})
        )
        rec = {"Site Name": site, "Season_Year": year,
               "window_start": dates[0].date().isoformat(),
               "window_end": dates[-1].date().isoformat(),
               "window_days": len(dates)}
        for name, (jcol, ocol) in VARS.items():
            valid = site_days[[jcol, ocol]].dropna()
            rec[f"{name}_paired_days"] = len(valid)
            rec[f"{name}_JMA_window_mean_c"] = valid[jcol].mean() if len(valid) else np.nan
            rec[f"{name}_OM_window_mean_c"] = valid[ocol].mean() if len(valid) else np.nan
            rec[f"{name}_mean_bias_jma_minus_om_c"] = (
                valid[jcol].mean() - valid[ocol].mean() if len(valid) else np.nan
            )
            rec[f"{name}_daily_rmse_c"] = (
                np.sqrt(np.mean((valid[jcol] - valid[ocol]) ** 2)) if len(valid) else np.nan
            )
        frost_jma = site_days["Temp_Min_JMA"].dropna()
        frost_om = site_days["Temp_Min"].dropna()
        rec["frost_days_JMA_min_lt_0"] = int((frost_jma < 0).sum()) if len(frost_jma) else np.nan
        rec["frost_days_OM_min_lt_0"] = int((frost_om < 0).sum()) if len(frost_om) else np.nan
        rec["frost_day_count_difference"] = (
            rec["frost_days_JMA_min_lt_0"] - rec["frost_days_OM_min_lt_0"]
            if pd.notna(rec["frost_days_JMA_min_lt_0"]) and pd.notna(rec["frost_days_OM_min_lt_0"])
            else np.nan
        )
        feature_rows.append(rec)
    feature_pairs = pd.DataFrame(feature_rows)
    feature_pairs.to_csv(OUT_FEATURES, index=False)
    pre_daily = pd.concat(pre_window_daily, ignore_index=True)
    pre_daily = pre_daily.merge(
        feature_pairs[["Site Name", "Season_Year", "Tmax_paired_days", "Tmin_paired_days"]],
        on=["Site Name", "Season_Year"], how="left", validate="many_to_one",
    )

    summaries = []
    station_feature_pairs = feature_pairs[
        (feature_pairs.Tmax_paired_days >= 28) & (feature_pairs.Tmin_paired_days >= 28)
    ]
    station_rows = []
    for name, (jcol, ocol) in VARS.items():
        summaries.append({"scope": "all_downloaded_months", "variable": name,
                          **metrics(paired, jcol, ocol),
                          "n_stations": paired.dropna(subset=[jcol, ocol])["Site Name"].nunique()})
        # Station-level pooled-day metrics avoid allowing the longest records
        # to hide how strongly individual sites disagree.
        site_metrics = [metrics(g, jcol, ocol) for _, g in paired.groupby("Site Name")]
        summaries.append({
            "scope": "station_median_all_months", "variable": name,
            "n_days": int(np.nanmedian([m["n_days"] for m in site_metrics])),
            **{f"median_{metric}": float(np.nanmedian([m[metric] for m in site_metrics]))
               for metric in ["bias_jma_minus_om_c", "mae_c", "rmse_c", "correlation"]},
            "n_stations": len(site_metrics),
        })
        paired_window = "Tmax_paired_days" if name == "Tmax" else "Tmin_paired_days"
        pre = pre_daily[pre_daily[paired_window] >= 28].dropna(subset=[jcol, ocol])
        summaries.append({"scope": "prebloom_daily_paired", "variable": name,
                          **metrics(pre, jcol, ocol),
                          "n_stations": pre.dropna(subset=[jcol, ocol])["Site Name"].nunique()})
        for site, group in pre.groupby("Site Name"):
            station_rows.append({"Site Name": site, "variable": name,
                                 **metrics(group, jcol, ocol)})

    good = station_feature_pairs
    feature_pairs_to_summarize = [
        ("Tmax_mean_bias_jma_minus_om_c", "Tmax_JMA_window_mean_c", "Tmax_OM_window_mean_c"),
        ("Tmin_mean_bias_jma_minus_om_c", "Tmin_JMA_window_mean_c", "Tmin_OM_window_mean_c"),
        ("frost_day_count_difference", "frost_days_JMA_min_lt_0", "frost_days_OM_min_lt_0"),
    ]
    for feature, jma_feature, om_feature in feature_pairs_to_summarize:
        vals = good[feature].dropna()
        corr = good.loc[vals.index, jma_feature].corr(good.loc[vals.index, om_feature]) if len(vals) > 1 else np.nan
        summaries.append({
            "scope": "prebloom_station_year_feature_difference", "variable": feature,
            "n_station_years": len(vals), "n_stations": good.loc[vals.index, "Site Name"].nunique(),
            "mean_difference": float(vals.mean()) if len(vals) else np.nan,
            "median_difference": float(vals.median()) if len(vals) else np.nan,
            "mae_difference": float(vals.abs().mean()) if len(vals) else np.nan,
            "rmse_difference": float(np.sqrt(np.mean(vals ** 2))) if len(vals) else np.nan,
            "JMA_OM_feature_correlation": float(corr) if pd.notna(corr) else np.nan,
        })
    station_summary = pd.DataFrame(station_rows).merge(
        station_feature_pairs.groupby("Site Name").agg(
            n_station_years=("Season_Year", "count"),
            Tmax_feature_bias_c=("Tmax_mean_bias_jma_minus_om_c", "mean"),
            Tmax_feature_rmse_c=("Tmax_daily_rmse_c", lambda x: float(np.sqrt(np.mean(x ** 2)))),
            Tmin_feature_bias_c=("Tmin_mean_bias_jma_minus_om_c", "mean"),
            Tmin_feature_rmse_c=("Tmin_daily_rmse_c", lambda x: float(np.sqrt(np.mean(x ** 2)))),
            frost_count_bias_days=("frost_day_count_difference", "mean"),
            frost_count_mae_days=("frost_day_count_difference", lambda x: float(x.abs().mean())),
        ).reset_index(), on="Site Name", how="left",
    )
    station_summary.to_csv(OUT_STATION, index=False)
    pd.DataFrame(summaries).to_csv(OUT_SUMMARY, index=False)
    print(f"Paired daily dates: {len(paired):,}; stations: {paired['Site Name'].nunique()}")
    print(f"Usable pre-bloom station-years (>=28 paired days for Tmax and Tmin): {len(good):,}; "
          f"stations: {good['Site Name'].nunique()}")
    print(f"Wrote {OUT_DAILY.name}, {OUT_FEATURES.name}, {OUT_STATION.name}, {OUT_SUMMARY.name}")


if __name__ == "__main__":
    main()
