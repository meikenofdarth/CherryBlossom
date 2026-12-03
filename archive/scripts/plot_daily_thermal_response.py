"""Plot training-fold thermal response curves on a common relative scale."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CURVES = ROOT / "data/daily_thermal_response_curves.csv"
OUTPUT = ROOT / "plots/daily_thermal_response_curves.png"
LABELS = {
    "degree_day": "Degree-day ramp",
    "q10_exponential": "Q10 exponential",
    "sigmoid": "Sigmoid",
    "monotone_spline": "Learned monotone spline",
}


def main():
    data = pd.read_csv(CURVES)
    data = data[data["validation"].eq("chronological")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True, constrained_layout=True)
    for ax, stage in zip(axes, ["First bloom", "Full bloom"]):
        part = data[data["bloom_stage"].eq(stage)]
        for law, label in LABELS.items():
            fit = part[part["law"].eq(law)]
            if fit.empty:
                continue
            matrix = fit.pivot(index="split", columns="temperature_c", values="rate").sort_index(axis=1)
            temps = matrix.columns.to_numpy(dtype=float)
            rates = matrix.to_numpy(dtype=float)
            reference = rates[:, np.flatnonzero(temps == 10.)[0]]
            relative = rates / reference[:, None]
            median = np.median(relative, axis=0)
            lower, upper = np.quantile(relative, [.1, .9], axis=0)
            ax.plot(temps, median, label=label)
            if len(rates) > 1:
                ax.fill_between(temps, lower, upper, alpha=.12)
        ax.axvline(10, color="black", lw=.7, alpha=.45)
        ax.axhline(1, color="black", lw=.7, alpha=.45)
        ax.set_title(stage)
        ax.set_xlabel("Daily mean temperature (°C)")
        ax.grid(alpha=.2)
    axes[0].set_ylabel("Relative development rate, R(T) / R(10°C)")
    axes[1].legend(frameon=False, fontsize=9)
    fig.suptitle("Thermal response laws selected within training folds")
    fig.savefig(OUTPUT, dpi=180)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
