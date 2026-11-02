"""Test whether climate-adjusted bloom residuals contain recurring signals.

The primary baseline includes a linear time trend and matched JMA February--
March temperature. A period scan (3 to at most 24 years) is calibrated against
an irregular-gap AR(1) null. The maximum scan statistic corrects for searching
many periods; Holm correction then controls familywise error across all
station-stage tests. March-only and temperature-only baselines are sensitivity
checks, not separate significance claims.

Run from the repository root:
    python3 scripts/climate_adjusted_recurrence_test.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize_scalar


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "station_year_weather_jma.csv"
OUTPUT = ROOT / "data" / "climate_adjusted_recurrence_test.csv"
PLOT = ROOT / "plots" / "climate_adjusted_recurrence_summary.png"
MIN_N = 40
MIN_PERIOD = 3.0
MAX_PERIOD_CAP = 24.0
N_FREQUENCIES = 400
N_SIMULATIONS = 1999
SEED = 20261004


def design(years, temperature, include_trend):
    cols = [np.ones(len(years))]
    if include_trend:
        centered = years - np.mean(years)
        cols.append(centered / max(float(np.std(centered)), 1.0))
    temp = np.asarray(temperature, dtype=float)
    cols.append((temp - temp.mean()) / max(float(temp.std()), 1e-8))
    return np.column_stack(cols)


def scan_setup(years, base_x):
    span = float(years.max() - years.min())
    max_period = min(MAX_PERIOD_CAP, span / 3.0)
    if max_period <= MIN_PERIOD:
        return None
    frequencies = np.linspace(1.0 / max_period, 1.0 / MIN_PERIOD, N_FREQUENCIES)
    q_matrices = []
    for frequency in frequencies:
        phase = 2 * np.pi * frequency * (years - years.mean())
        sinusoid = np.column_stack((np.sin(phase), np.cos(phase)))
        # Remove the base model components before testing the period terms.
        residualized = sinusoid - base_x @ np.linalg.lstsq(base_x, sinusoid, rcond=None)[0]
        q, _ = np.linalg.qr(residualized, mode="reduced")
        q_matrices.append(q)
    return frequencies, np.stack(q_matrices, axis=0)


def scan_statistic(residuals, q_matrices):
    centered = residuals - residuals.mean()
    total = float(centered @ centered)
    if total <= 1e-12:
        return np.zeros(len(q_matrices))
    # q matrices have shape (frequency, observations, 2).
    projections = np.einsum("fnp,n->fp", q_matrices, centered, optimize=True)
    return np.sum(projections**2, axis=1) / total


def fit_ar1_irregular(years, residuals):
    residuals = np.asarray(residuals, dtype=float)
    residuals = residuals - residuals.mean()
    gaps = np.diff(years).astype(int)
    left, right = residuals[:-1], residuals[1:]

    def objective(phi):
        errors = right - phi**gaps * left
        return float(errors @ errors)

    fit = minimize_scalar(objective, bounds=(-0.95, 0.95), method="bounded")
    phi = float(fit.x)
    stationary_sd = float(np.std(residuals, ddof=1))
    return phi, max(stationary_sd, 1e-6)


def simulate_irregular_ar1(years, phi, stationary_sd, rng):
    out = np.empty(len(years), dtype=float)
    out[0] = rng.normal(scale=stationary_sd)
    for i, gap in enumerate(np.diff(years).astype(int), start=1):
        transition = phi**int(gap)
        innovation_sd = stationary_sd * np.sqrt(max(1.0 - transition**2, 1e-8))
        out[i] = transition * out[i - 1] + rng.normal(scale=innovation_sd)
    return out


def bootstrap_pvalue(years, base_x, observed_residual, observed_max, rng):
    phi, stationary_sd = fit_ar1_irregular(years, observed_residual)
    setup = scan_setup(years, base_x)
    if setup is None:
        return np.nan, phi
    _, q_matrices = setup
    exceedances = 0
    for _ in range(N_SIMULATIONS):
        noise = simulate_irregular_ar1(years, phi, stationary_sd, rng)
        # Refit the baseline in each replicate, matching the observed workflow.
        simulated_residual = noise - base_x @ np.linalg.lstsq(base_x, noise, rcond=None)[0]
        max_stat = float(np.max(scan_statistic(simulated_residual, q_matrices)))
        exceedances += max_stat >= observed_max
    return (exceedances + 1) / (N_SIMULATIONS + 1), phi


def holm_adjust(pvalues):
    pvalues = np.asarray(pvalues, dtype=float)
    order = np.argsort(pvalues)
    adjusted = np.empty_like(pvalues)
    running = 0.0
    count = len(pvalues)
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (count - rank) * pvalues[index]))
        adjusted[index] = running
    return adjusted


def main():
    data = pd.read_csv(INPUT)
    data = data.loc[data["Main_Analysis_Eligible"].fillna(False)].copy()
    data["Year"] = pd.to_numeric(data["Year"], errors="coerce")
    rng = np.random.default_rng(SEED)
    records = []
    for station, group in data.groupby("Site Name", sort=True):
        for stage, y_col in [("First bloom", "First_DOY"), ("Full bloom", "Full_DOY")]:
            subset = group[["Year", y_col, "Feb_Mar_Temp", "Mar_Temp"]].dropna().sort_values("Year")
            if len(subset) < MIN_N:
                continue
            years = subset["Year"].to_numpy(dtype=float)
            y = subset[y_col].to_numpy(dtype=float)
            max_period = min(MAX_PERIOD_CAP, (years.max() - years.min()) / 3.0)
            if max_period <= MIN_PERIOD:
                continue

            # Primary scan and AR(1) bootstrap use trend + February/March temp.
            primary_x = design(years, subset["Feb_Mar_Temp"].to_numpy(), True)
            beta = np.linalg.lstsq(primary_x, y, rcond=None)[0]
            primary_resid = y - primary_x @ beta
            setup = scan_setup(years, primary_x)
            frequencies, q_matrices = setup
            powers = scan_statistic(primary_resid, q_matrices)
            best_index = int(np.argmax(powers))
            pvalue, phi = bootstrap_pvalue(years, primary_x, primary_resid,
                                           float(powers[best_index]), rng)

            row = {
                "station": station,
                "bloom_stage": stage,
                "n": len(subset),
                "start_year": int(years.min()),
                "end_year": int(years.max()),
                "max_gap_years": int(np.diff(years).max()),
                "max_tested_period_years": float(max_period),
                "primary_baseline": "linear trend + Feb-Mar temperature",
                "ar1_phi_estimate": phi,
                "peak_period_years": float(1.0 / frequencies[best_index]),
                "peak_partial_variance_fraction": float(powers[best_index]),
                "ar1_max_scan_pvalue": pvalue,
            }

            for label, temp_col, include_trend in [
                ("temperature_only_feb_mar", "Feb_Mar_Temp", False),
                ("trend_plus_march", "Mar_Temp", True),
            ]:
                alt_x = design(years, subset[temp_col].to_numpy(), include_trend)
                alt_resid = y - alt_x @ np.linalg.lstsq(alt_x, y, rcond=None)[0]
                alt_freq, alt_q = scan_setup(years, alt_x)
                alt_power = scan_statistic(alt_resid, alt_q)
                alt_i = int(np.argmax(alt_power))
                row[f"{label}_peak_period_years"] = float(1.0 / alt_freq[alt_i])
                row[f"{label}_peak_partial_variance_fraction"] = float(alt_power[alt_i])
            records.append(row)

    result = pd.DataFrame(records)
    if not result.empty:
        result["holm_pvalue_station_stage"] = holm_adjust(result["ar1_max_scan_pvalue"])
        result["holm_significant_0_05"] = result["holm_pvalue_station_stage"] < 0.05
        result.to_csv(OUTPUT, index=False)
        fig, ax = plt.subplots(figsize=(12, 7), constrained_layout=True)
        for stage, marker, color in [("First bloom", "o", "#b04a78"),
                                     ("Full bloom", "s", "#3873ac")]:
            panel = result.loc[result["bloom_stage"].eq(stage)]
            ax.scatter(panel["peak_period_years"],
                       -np.log10(panel["ar1_max_scan_pvalue"]),
                       marker=marker, color=color, s=48, alpha=.8, label=stage)
        ax.axhline(-np.log10(.05), color="0.3", ls="--", lw=1,
                   label="Unadjusted p = 0.05")
        for _, row in result.loc[result["ar1_max_scan_pvalue"] < .1].iterrows():
            ax.annotate(f"{row['station']} ({row['bloom_stage'].split()[0].lower()})",
                        (row["peak_period_years"], -np.log10(row["ar1_max_scan_pvalue"])),
                        xytext=(4, 4), textcoords="offset points", fontsize=7)
        ax.set(xlabel="Best-scanning period (years)",
               ylabel="$-\\log_{10}$(AR(1) max-scan p-value)",
               title="Climate-adjusted period screen across JMA-matched stations")
        ax.grid(alpha=.2)
        ax.legend()
        fig.savefig(PLOT, dpi=180)
        plt.close(fig)
        print(f"Station-stage tests: {len(result)}; stations: {result['station'].nunique()}")
        print(f"Period range: {MIN_PERIOD:g} to at most {MAX_PERIOD_CAP:g} years, requiring ≥3 repeats")
        print(f"Monte Carlo draws per station-stage test: {N_SIMULATIONS}")
        print(f"Holm-significant tests: {int(result['holm_significant_0_05'].sum())}")
        print("Lowest adjusted p-values:")
        cols = ["station", "bloom_stage", "n", "peak_period_years",
                "peak_partial_variance_fraction", "ar1_phi_estimate",
                "ar1_max_scan_pvalue", "holm_pvalue_station_stage"]
        print(result.sort_values("holm_pvalue_station_stage")[cols].head(12).round(4).to_string(index=False))
        print(f"Wrote {OUTPUT.relative_to(ROOT)}")
        print(f"Wrote {PLOT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
