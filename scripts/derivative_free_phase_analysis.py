"""Derivative-free dependence and return-map diagnostics for bloom anomalies.

Fits a station- and bloom-stage-specific linear trend + February--March
temperature model, then summarizes residual dependence using actual calendar
lags only. Return maps use residuals directly and do not use a spline or a
numerical derivative.

Run from the repository root:
    python3 scripts/derivative_free_phase_analysis.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
INPUT = DATA / "station_year_weather_jma.csv"
SUMMARY = DATA / "derivative_free_dependence.csv"
MAPS = DATA / "derivative_free_return_maps.csv"
FIGURE = ROOT / "plots" / "derivative_free_return_maps.png"
ACF_MAX_LAG = 10
PACF_MAX_LAG = 5
MIN_LAG_PAIRS = 12
REPRESENTATIVE_STATIONS = ["Kyoto", "Wakkanai", "Kagoshima", "Osaka"]


def lag_pairs(years: np.ndarray, values: np.ndarray, lag: int):
    by_year = dict(zip(years.astype(int), values.astype(float)))
    paired_years = sorted(year for year in by_year if year - lag in by_year)
    if not paired_years:
        return np.array([]), np.array([]), np.array([], dtype=int)
    earlier = np.array([by_year[year - lag] for year in paired_years], dtype=float)
    later = np.array([by_year[year] for year in paired_years], dtype=float)
    return earlier, later, np.asarray(paired_years, dtype=int)


def pair_correlation(years: np.ndarray, values: np.ndarray, lag: int):
    earlier, later, _ = lag_pairs(years, values, lag)
    if len(earlier) < MIN_LAG_PAIRS or np.std(earlier) == 0 or np.std(later) == 0:
        return float("nan"), len(earlier)
    return float(np.corrcoef(earlier, later)[0, 1]), len(earlier)


def pacf_at_lag(years: np.ndarray, values: np.ndarray, lag: int):
    by_year = dict(zip(years.astype(int), values.astype(float)))
    target_years = [
        year for year in by_year
        if all(year - offset in by_year for offset in range(1, lag + 1))
    ]
    if len(target_years) < max(MIN_LAG_PAIRS, lag + 5):
        return float("nan"), len(target_years)
    target = np.array([by_year[year] for year in target_years], dtype=float)
    predictors = np.array([
        [by_year[year - offset] for offset in range(1, lag + 1)]
        for year in target_years
    ], dtype=float)
    fitted = sm.OLS(target, sm.add_constant(predictors, has_constant="add")).fit()
    t_value = float(fitted.tvalues[-1])
    partial_r = t_value / np.sqrt(t_value**2 + fitted.df_resid)
    return float(partial_r), len(target_years)


def choose_delay(acf_values: dict[int, float]) -> tuple[int | None, str]:
    # Standard first 1/e ACF decay rule; do not invent a delay if the observed
    # dependence does not cross the threshold within the tested range.
    for lag in sorted(acf_values):
        value = acf_values[lag]
        if np.isfinite(value) and value <= 1 / np.e:
            return lag, "first ACF lag at or below 1/e"
    return None, "ACF did not cross 1/e within tested lags"


def analyze_series(site: str, stage: str, group: pd.DataFrame):
    outcome = "First_DOY" if stage == "First bloom" else "Full_DOY"
    data = group[["Year", outcome, "Feb_Mar_Temp"]].dropna().sort_values("Year").copy()
    if len(data) < 20:
        return None, pd.DataFrame()
    years = data["Year"].to_numpy(dtype=int)
    y = data[outcome].to_numpy(dtype=float)
    temp = data["Feb_Mar_Temp"].to_numpy(dtype=float)
    centered_year = years - years.mean()
    design = sm.add_constant(np.column_stack([temp, centered_year]), has_constant="add")
    fit = sm.OLS(y, design).fit()
    residual = np.asarray(fit.resid, dtype=float)
    scale = float(np.std(residual, ddof=1))
    if scale > 0:
        standardized = residual / scale
    else:
        standardized = residual.copy()

    acf = {}
    acf_counts = {}
    pacf = {}
    pacf_counts = {}
    for lag in range(1, ACF_MAX_LAG + 1):
        acf[lag], acf_counts[lag] = pair_correlation(years, standardized, lag)
    for lag in range(1, PACF_MAX_LAG + 1):
        pacf[lag], pacf_counts[lag] = pacf_at_lag(years, standardized, lag)
    selected_tau, delay_rule = choose_delay(acf)
    plot_tau = selected_tau if selected_tau is not None else 1

    summary = {
        "Station": site,
        "Bloom_Stage": stage,
        "N": len(data),
        "Start_Year": int(years.min()),
        "End_Year": int(years.max()),
        "Max_Calendar_Gap_Years": int(np.diff(years).max()) if len(years) > 1 else 0,
        "Temperature_Slope": float(fit.params[1]),
        "Year_Slope_Per_Year": float(fit.params[2]),
        "Residual_SD_Days": scale,
        "Residual_Durbin_Watson_Row_Order": float(sm.stats.stattools.durbin_watson(residual)),
        "Selected_Delay_Years": selected_tau,
        "Delay_Rule": delay_rule,
        "Plot_Delay_Years": plot_tau,
    }
    for lag, value in acf.items():
        summary[f"ACF_Lag_{lag}"] = value
        summary[f"ACF_Pairs_Lag_{lag}"] = acf_counts[lag]
    for lag, value in pacf.items():
        summary[f"PACF_Lag_{lag}"] = value
        summary[f"PACF_Contiguous_Windows_Lag_{lag}"] = pacf_counts[lag]

    earlier, later, target_years = lag_pairs(years, standardized, plot_tau)
    map_rows = pd.DataFrame({
        "Station": site,
        "Bloom_Stage": stage,
        "Year": target_years,
        "Delay_Years": plot_tau,
        "Residual_t_minus_tau_SD": earlier,
        "Residual_t_SD": later,
        "Selected_Delay": selected_tau is not None,
    })
    return summary, map_rows


def make_plot(maps: pd.DataFrame, summary: pd.DataFrame):
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(4, 2, figsize=(10, 13), constrained_layout=True)
    for row, station in enumerate(REPRESENTATIVE_STATIONS):
        for col, stage in enumerate(["First bloom", "Full bloom"]):
            ax = axes[row, col]
            subset = maps.loc[
                maps["Station"].eq(station) & maps["Bloom_Stage"].eq(stage)
            ]
            info = summary.loc[
                summary["Station"].eq(station) & summary["Bloom_Stage"].eq(stage)
            ]
            if subset.empty or info.empty:
                ax.set_axis_off()
                continue
            tau = int(subset["Delay_Years"].iloc[0])
            ax.scatter(subset["Residual_t_minus_tau_SD"], subset["Residual_t_SD"],
                       c=subset["Year"], cmap="viridis", s=23, alpha=0.85)
            low = min(subset["Residual_t_minus_tau_SD"].min(), subset["Residual_t_SD"].min())
            high = max(subset["Residual_t_minus_tau_SD"].max(), subset["Residual_t_SD"].max())
            ax.plot([low, high], [low, high], color="gray", lw=0.8, ls="--")
            ax.set_title(f"{station} · {stage} · delay={tau} year(s)")
            ax.set_xlabel(r"Temperature/trend-adjusted residual $x_{t-\tau}$ (SD)")
            ax.set_ylabel(r"Temperature/trend-adjusted residual $x_t$ (SD)")
            ax.grid(alpha=0.2)
    fig.suptitle("Derivative-free return maps for representative JMA stations", fontsize=13)
    fig.savefig(FIGURE, dpi=180)
    plt.close(fig)


def main():
    data = pd.read_csv(INPUT)
    data = data.loc[data["Main_Analysis_Eligible"].astype(bool)].copy()
    summary_rows = []
    map_frames = []
    for station, group in data.groupby("Site Name", sort=True):
        for stage in ["First bloom", "Full bloom"]:
            summary, maps = analyze_series(station, stage, group)
            if summary is not None:
                summary_rows.append(summary)
                if not maps.empty:
                    map_frames.append(maps)
    summary = pd.DataFrame(summary_rows)
    maps = pd.concat(map_frames, ignore_index=True) if map_frames else pd.DataFrame()
    summary.to_csv(SUMMARY, index=False)
    maps.to_csv(MAPS, index=False)
    make_plot(maps, summary)

    print(f"Station-stage series analyzed: {len(summary)}")
    print(f"Series with a 1/e ACF delay within {ACF_MAX_LAG} years: "
          f"{summary['Selected_Delay_Years'].notna().sum()}")
    for stage, group in summary.groupby("Bloom_Stage"):
        print(f"{stage}: median ACF(1)={group['ACF_Lag_1'].median():.3f}; "
              f"median PACF(1)={group['PACF_Lag_1'].median():.3f}; "
              f"median valid lag-1 pairs={group['ACF_Pairs_Lag_1'].median():.0f}")
    print(f"Wrote {SUMMARY.relative_to(ROOT)}")
    print(f"Wrote {MAPS.relative_to(ROOT)}")
    print(f"Wrote {FIGURE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
