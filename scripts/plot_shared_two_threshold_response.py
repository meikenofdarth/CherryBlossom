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
SCORES = ROOT / "data/shared_two_threshold_scores.csv"
RMSE_OUTPUT = ROOT / "plots/matched_model_rmse.png"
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

    # Compare saved held-out scores with paired station/fold units retained in the CSV.
    scores = pd.read_csv(SCORES)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    panels = [
        ("chronological", "First bloom", "Chronological holdout", "Station Feb-Mar linear"),
        ("chronological", "Full bloom", "Chronological holdout", "Station Feb-Mar linear"),
        ("leave_one_station_out", "First bloom", "Leave-one-station-out", "Pooled Feb-Mar temperature + latitude"),
        ("leave_one_station_out", "Full bloom", "Leave-one-station-out", "Pooled Feb-Mar temperature + latitude"),
    ]
    model_order = ["Feb-Mar linear baseline", "Calibrated degree-day", "Q10 exponential",
                   "Sigmoid response", "Learned monotone spline"]
    model_colors = {name: color for name, color in zip(
        model_order, ["#333333", "#2878b5", "#e07a1f", "#55a868", "#8172b2"])}
    for ax, (validation, stage, validation_title, baseline) in zip(axes.flat, panels):
        subset = scores[scores["validation"].eq(validation) & scores["bloom_stage"].eq(stage)].copy()
        subset["display_model"] = subset["model"].replace({baseline: "Feb-Mar linear baseline"})
        medians = subset.groupby("display_model")["test_rmse_days"].median()
        labels = [name for name in model_order if name in medians.index]
        y = np.arange(len(labels))
        for yi, label in zip(y, labels):
            ax.scatter(medians[label], yi, s=45, color=model_colors[label], zorder=3)
        ax.set_yticks(y, labels)
        ax.invert_yaxis()
        baseline_short = "station Feb-Mar baseline" if validation == "chronological" else "pooled Feb-Mar + latitude baseline"
        ax.set(xlabel="Test RMSE (days)", title=f"{stage} · {validation_title}\n{baseline_short}")
        ax.grid(axis="x", alpha=.22)
    fig.suptitle("Median held-out bloom-date RMSE by validation design\n"
                 "Points summarize matched station/fold scores across 20 stations", fontsize=13)
    fig.savefig(RMSE_OUTPUT, dpi=200)
    print(f"Wrote {RMSE_OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
