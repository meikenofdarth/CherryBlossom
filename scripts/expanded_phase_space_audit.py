"""Extend the smooth phase-space plot audit to long paired station records.

Stations are selected by paired first/full bloom coverage (at least 60 years),
not by visual resemblance to a loop. Each output keeps the teammate-style
calendar-time and state-derivative panels while comparing the established
spline smoothers and a seven-year Gaussian smoother.
"""

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.interpolate import UnivariateSpline


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "JMA-kaggle_dataest"
AUDIT = ROOT / "data" / "advanced_dynamics_station_audit.csv"
OUT_PLOTS = ROOT / "plots" / "expanded_phase_space_audit"
OUT_CSV = ROOT / "data" / "expanded_phase_space_audit.csv"
MIN_PAIRED_YEARS = 60
GRID_SIZE = 500
SPLINES = [(5, "#377eb8"), (25, "#e68613"), (100, "#d62728")]
KERNEL_H = 7.0


def doy(value):
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return np.nan
    if (parsed.month, parsed.day) == (2, 29):
        return 59.5
    return date(2001, parsed.month, parsed.day).timetuple().tm_yday


def load_station(path, site):
    frame = pd.read_csv(path)
    row = frame.loc[frame["Site Name"].eq(site)]
    if row.empty:
        return np.array([]), np.array([])
    row = row.iloc[0]
    pairs = [(int(c), doy(row[c])) for c in frame.columns if str(c).strip().isdigit()]
    pairs = sorted((y, x) for y, x in pairs if not np.isnan(x))
    return (np.asarray([p[0] for p in pairs], dtype=float),
            np.asarray([p[1] for p in pairs], dtype=float))


def gaussian_smooth(years, values, grid, bandwidth):
    delta = years[None, :] - grid[:, None]
    weights = np.exp(-0.5 * (delta / bandwidth) ** 2)
    total = weights.sum(axis=1)
    estimate = weights @ values / total
    derivative = np.sum(weights * delta * (values[None, :] - estimate[:, None]), axis=1)
    derivative /= bandwidth**2 * total
    return estimate, derivative


def closure(x, dx, sx, sd):
    # Fix both scales from the observed series and its annual finite
    # differences. This keeps smoother comparisons on a common coordinate
    # system, matching the earlier four-station sensitivity audit.
    path = np.column_stack((x / sx, dx / sd))
    length = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
    endpoint = float(np.linalg.norm(path[-1] - path[0]))
    return endpoint, endpoint / length if length else np.nan


def main():
    OUT_PLOTS.mkdir(parents=True, exist_ok=True)
    audit = pd.read_csv(AUDIT)
    eligible = audit.loc[audit["common_first_full_n"] >= MIN_PAIRED_YEARS]
    records = []
    colors = {5: "#377eb8", 25: "#e68613", 100: "#d62728"}
    stages = [
        ("First bloom", DATA / "sakura_first_bloom_dates.csv", "#b04a78"),
        ("Full bloom", DATA / "sakura_full_bloom_dates.csv", "#b23a3a"),
    ]

    for _, station_row in eligible.iterrows():
        site = station_row["site_name"]
        fig, axes = plt.subplots(2, 2, figsize=(14, 9), constrained_layout=True)
        fig.suptitle(f"{site}: bloom timing and phase-space smoothing audit\n"
                     f"paired first/full years ≥ {MIN_PAIRED_YEARS}; spline s=25n highlighted")
        for i, (stage, source, base_color) in enumerate(stages):
            years, values = load_station(source, site)
            ax_time, ax_phase = axes[i]
            if len(years) < MIN_PAIRED_YEARS:
                ax_time.text(.5, .5, "Insufficient observations", ha="center")
                ax_phase.axis("off")
                continue
            grid = np.linspace(years.min(), years.max(), GRID_SIZE)
            raw_dx = np.gradient(values, years)
            scale_x = max(float(np.ptp(values)), 1.0)
            scale_dx = max(float(np.ptp(raw_dx)), 0.1)
            ax_time.scatter(years, values, s=13, alpha=.45, color=base_color,
                            label="Observed bloom date")
            ax_phase.scatter(values, raw_dx, s=12, alpha=.35, color="0.55",
                             label="Annual finite differences")
            for sn, color in SPLINES:
                spline = UnivariateSpline(years, values, s=sn * len(years))
                smooth_x, smooth_dx = spline(grid), spline.derivative()(grid)
                ax_time.plot(grid, smooth_x, color=color, lw=2 if sn == 25 else 1.35,
                             label=f"Spline s/n={sn}")
                ax_phase.plot(smooth_x, smooth_dx, color=color, lw=2 if sn == 25 else 1.35,
                              label=f"Spline s/n={sn}")
                endpoint, ratio = closure(smooth_x, smooth_dx, scale_x, scale_dx)
                fit = spline(years)
                records.append({"station": site, "bloom_stage": stage,
                                "method": f"spline_s{sn}n", "n": len(years),
                                "start_year": int(years.min()), "end_year": int(years.max()),
                                "fit_rmse_days": float(np.sqrt(np.mean((values-fit)**2))),
                                "scaled_endpoint_distance": endpoint,
                                "endpoint_distance_over_path_length": ratio,
                                "species_notes": station_row["first_bloom_species_notes"]})
            gx, gdx = gaussian_smooth(years, values, grid, KERNEL_H)
            ax_time.plot(grid, gx, color="#4daf4a", ls="--", lw=1.7,
                         label=f"Gaussian h={KERNEL_H:g} y")
            ax_phase.plot(gx, gdx, color="#4daf4a", ls="--", lw=1.7,
                          label=f"Gaussian h={KERNEL_H:g} y")
            endpoint, ratio = closure(gx, gdx, scale_x, scale_dx)
            records.append({"station": site, "bloom_stage": stage,
                            "method": f"gaussian_h{KERNEL_H:g}y", "n": len(years),
                            "start_year": int(years.min()), "end_year": int(years.max()),
                            "fit_rmse_days": np.nan,
                            "scaled_endpoint_distance": endpoint,
                            "endpoint_distance_over_path_length": ratio,
                            "species_notes": station_row["first_bloom_species_notes"]})
            ax_time.set(title=f"{stage}: time series (n={len(years)}, {years.min():.0f}–{years.max():.0f})",
                        xlabel="Year", ylabel="Bloom date (day of year)")
            ax_phase.set(title=f"{stage}: phase path", xlabel="Bloom date (day of year)",
                         ylabel="Rate (days/year)")
            ax_phase.axhline(0, color="0.35", lw=.7)
            ax_time.legend(fontsize=7, ncol=2)
            ax_phase.legend(fontsize=7, ncol=2)
            ax_time.grid(alpha=.2)
            ax_phase.grid(alpha=.2)
        safe = "".join(c if c.isalnum() else "_" for c in site).strip("_").lower()
        fig.savefig(OUT_PLOTS / f"{safe}_phase_audit.png", dpi=160)
        plt.close(fig)

    result = pd.DataFrame(records)
    result.to_csv(OUT_CSV, index=False)
    print(f"Eligible long paired-record stations: {len(eligible)}")
    print(f"Stage-method diagnostics: {len(result)}")
    print("Median endpoint-distance/path-length by method:")
    print(result.groupby("method")["endpoint_distance_over_path_length"].median().round(3).to_string())
    print(f"Wrote {OUT_CSV.relative_to(ROOT)} and {len(eligible)} plots to {OUT_PLOTS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
