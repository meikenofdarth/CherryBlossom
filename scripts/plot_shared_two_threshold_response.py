"""Plot cross-validated common R(T) curves from the ordered-threshold fit."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CURVES = ROOT / "data/shared_two_threshold_curves.csv"
OUTPUT = ROOT / "plots/shared_two_threshold_response.png"
LABELS = {"degree_day":"Degree-day", "q10_exponential":"Q10 exponential",
          "sigmoid":"Sigmoid", "monotone_spline":"Monotone spline"}


def main():
    data = pd.read_csv(CURVES)
    data = data[data["validation"].eq("chronological")]
    fig, ax = plt.subplots(figsize=(8.5, 5.2), constrained_layout=True)
    for law, label in LABELS.items():
        part = data[data["response_law"].eq(law)]
        matrix = part.pivot(index="split", columns="temperature_c", values="rate").sort_index(axis=1)
        if matrix.empty:
            continue
        temperatures = matrix.columns.to_numpy(dtype=float)
        rates = matrix.to_numpy(dtype=float)
        at_10 = rates[:, np.flatnonzero(temperatures == 10.)[0]]
        relative = rates / at_10[:, None]
        ax.plot(temperatures, np.median(relative, axis=0), label=label)
        if len(relative) > 1:
            ax.fill_between(temperatures, np.quantile(relative,.1,axis=0),
                            np.quantile(relative,.9,axis=0), alpha=.12)
    ax.axvline(10,color="black",lw=.7,alpha=.5)
    ax.axhline(1,color="black",lw=.7,alpha=.5)
    ax.set(xlabel="Daily mean temperature (°C)",
           ylabel="Relative common development rate, R(T) / R(10°C)",
           title="Shared thermal response fitted to first and full bloom")
    ax.grid(alpha=.2)
    ax.legend(frameon=False)
    fig.savefig(OUTPUT,dpi=180)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
