"""Compare available Open-Meteo Feb/Mar summaries with JMA daily means.

This is a limited monthly comparison. It does not validate daily Open-Meteo
values, because no daily Open-Meteo file is currently stored in the project.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
OPEN_METEO = ROOT / "data/jma_temperatures.csv"
OUTPUT = ROOT / "data/weather_source_monthly_validation.csv"


def main() -> None:
    daily = pd.read_csv(DAILY, parse_dates=["Date"])
    daily = daily[daily["Month"].isin([2, 3])]
    jma = (daily.groupby(["Site Name", "Year", "Month"], as_index=False)
           .agg(JMA_Daily_Mean=("Temp", "mean"), JMA_Days=("Date", "nunique")))

    open_meteo = pd.read_csv(OPEN_METEO)
    open_meteo = open_meteo.melt(
        id_vars=["Site Name", "Year"],
        value_vars=["Feb_Temp", "Mar_Temp"],
        var_name="Month_Label", value_name="OpenMeteo_Monthly_Mean",
    )
    open_meteo["Month"] = open_meteo["Month_Label"].map({"Feb_Temp": 2, "Mar_Temp": 3})
    paired = jma.merge(open_meteo, on=["Site Name", "Year", "Month"], how="inner")
    paired["Difference_OpenMeteo_minus_JMA"] = (
        paired["OpenMeteo_Monthly_Mean"] - paired["JMA_Daily_Mean"]
    )
    paired.to_csv(OUTPUT, index=False)

    rows = []
    for (site, month), group in paired.groupby(["Site Name", "Month"]):
        delta = group["Difference_OpenMeteo_minus_JMA"]
        rows.append({
            "Site Name": site,
            "Month": month,
            "Paired Years": len(group),
            "Mean Bias OpenMeteo_minus_JMA": delta.mean(),
            "MAE": delta.abs().mean(),
            "RMSE": np.sqrt(np.mean(delta ** 2)),
            "Correlation": group["OpenMeteo_Monthly_Mean"].corr(group["JMA_Daily_Mean"]),
            "Mean JMA Days": group["JMA_Days"].mean(),
        })
    summary = pd.DataFrame(rows)
    summary_path = OUTPUT.with_name("weather_source_monthly_validation_summary.csv")
    summary.to_csv(summary_path, index=False)

    print(f"Paired station-month-years: {len(paired):,}")
    print(f"Stations: {paired['Site Name'].nunique()}")
    print(f"Month range: {paired['Year'].min()}-{paired['Year'].max()}")
    print("Pooled monthly comparison:")
    delta = paired["Difference_OpenMeteo_minus_JMA"]
    print(f"  Bias: {delta.mean():.3f} C")
    print(f"  MAE:  {delta.abs().mean():.3f} C")
    print(f"  RMSE: {np.sqrt(np.mean(delta ** 2)):.3f} C")
    print(f"  Correlation: {paired['OpenMeteo_Monthly_Mean'].corr(paired['JMA_Daily_Mean']):.3f}")
    print(f"Wrote paired values: {OUTPUT.relative_to(ROOT)}")
    print(f"Wrote station/month summary: {summary_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
