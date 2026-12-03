"""Figures for the phase-wise parameter section of docs/report.tex.

Reads saved outputs of H46, H55, H57 and H58 (no new model selection) and
writes four PNGs to plots/piecewise/. The Kyoto panel refits the H55 model
with the functions in kyoto_piecewise_parameter_phases.py so the full fitted
path and the time-varying March slope can be drawn.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "plots" / "piecewise"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
from kyoto_piecewise_parameter_phases import (  # noqa: E402
    load_kyoto_pair, fit_phase_model, predict,
)
from scipy.special import expit  # noqa: E402

# Categorical slots in fixed order (validated default palette).
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def kyoto_phase_figure():
    year, temp, bloom = load_kyoto_pair()
    scores = pd.read_csv(DATA / "kyoto_piecewise_phase_model_scores.csv")
    cutoff = 1980
    train = year <= cutoff
    colors = {0: BLUE, 1: ORANGE, 2: AQUA}
    labels = {0: "No transition", 1: "One transition", 2: "Two transitions"}

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9),
                             gridspec_kw={"width_ratios": [1.5, 1.1, 1.0]})
    ax = axes[0]
    ax.axvspan(cutoff + 0.5, year.max() + 1, color="#f2f2f2", zorder=0, lw=0)
    ax.text(cutoff + 2, bloom.min() - 1.0, "held out", color=INK2, fontsize=9, va="top")
    ax.plot(year, bloom, "o", ms=3.2, color="#9a9a9a", label="Observed", zorder=2)

    ax_slope = axes[1]
    grid = np.linspace(year.min(), year.max(), 400)
    for k in (0, 1, 2):
        fit = fit_phase_model(year[train], temp[train], bloom[train], k)
        ax.plot(year, predict(fit, year, temp), "-", lw=1.6, color=colors[k],
                label=labels[k], zorder=3)
        # March-temperature slope as a function of year: b_T + sum(ramp * gamma_T)
        coef = fit["coefficients"]
        slope = np.full_like(grid, coef[2])
        for j, (mid, scale) in enumerate(fit["transitions"]):
            slope += expit((grid - mid) / scale) * coef[3 + 3 * j + 2]
        ax_slope.plot(grid, slope, lw=2, color=colors[k], label=labels[k])
        for mid, _ in fit["transitions"]:
            ax_slope.axvline(mid, color=colors[k], lw=0.8, ls=":")
    ax.set_xlabel("Year")
    ax.set_ylabel("Full-bloom day of year")
    ax.set_title(f"(a) Kyoto fits, trained 1881–{cutoff}")
    ax.legend(loc="upper right", fontsize=8.5, ncol=2, bbox_to_anchor=(1.0, 1.0))
    ax.set_ylim(bloom.min() - 3, bloom.max() + 6)

    ax_slope.axvspan(cutoff + 0.5, year.max() + 1, color="#f2f2f2", zorder=0, lw=0)
    ax_slope.set_xlabel("Year")
    ax_slope.set_ylabel("March-temperature slope (days/°C)")
    ax_slope.set_title("(b) Phase-wise temperature slope")

    ax = axes[2]
    for k in (0, 1, 2):
        s = scores[scores.n_transitions == k].sort_values("training_cutoff_year")
        ax.plot(s.training_cutoff_year, s.test_rmse_days, "-o", lw=2, ms=7,
                color=colors[k], label=labels[k], mec="white", mew=1.5)
    ax.set_xticks([1960, 1970, 1980, 1990])
    ax.set_xlabel("Training cutoff year")
    ax.set_ylabel("Held-out RMSE (days)")
    ax.set_title("(c) Held-out error by cutoff")
    ax.set_ylim(0, None)
    ax.legend(fontsize=8.5, loc="lower center")
    fig.tight_layout()
    fig.savefig(OUT / "kyoto_phase_ramps.png")
    plt.close(fig)


def tanh_station_figure():
    scores = pd.read_csv(DATA / "paper_nld_tanh_holdout_scores.csv")
    phen = pd.read_csv(DATA / "station_year_phenology.csv")
    k = phen[(phen["Site Name"] == "Kyoto")].dropna(subset=["Full_DOY"])
    t, d = k.Year.to_numpy(float), k.Full_DOY.to_numpy(float)
    train = t <= 1990
    p = scores[(scores.Stage == "Full") & (scores.Site_Name == "Kyoto")].iloc[0]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0), gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    ax.axvspan(1990.5, t.max() + 1, color="#f2f2f2", zorder=0, lw=0)
    ax.plot(t, d, "o", ms=3.5, color="#9a9a9a", label="Observed")
    grid = np.linspace(t.min(), t.max(), 400)
    b = np.polyfit(t[train], d[train], 1)
    ax.plot(grid, np.polyval(b, grid), lw=2, color=BLUE, label="Linear trend")
    tanh = p.Tanh_c0_DOY + p.Tanh_c_DOY * np.tanh(p.Tanh_a_per_decade * (grid - p.Tanh_midpoint_year) / 10)
    ax.plot(grid, tanh, lw=2, color=ORANGE, label="Phase-wise tanh solution")
    ax.text(1991.5, d.max(), "held out", color=INK2, fontsize=9, va="top")
    ax.set_xlabel("Year")
    ax.set_ylabel("Full-bloom day of year")
    ax.set_title("(a) Kyoto full bloom, trained 1953–1990")
    ax.legend(fontsize=8.5, loc="lower left")

    ax = axes[1]
    lim = [2, 250]
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.plot(lim, lim, color=INK2, lw=1, ls="--", zorder=1)
    for stage, col in (("First", BLUE), ("Full", ORANGE)):
        s = scores[scores.Stage == stage]
        ax.scatter(s.Linear_RMSE_Days, s.Tanh_RMSE_Days, s=22, color=col, alpha=0.75,
                   edgecolor="white", linewidth=0.6, label=f"{stage} bloom (n={len(s)})", zorder=2)
    ax.legend(fontsize=8.5, loc="center right")
    ticks = [2, 5, 10, 20, 50, 100, 200]
    ax.set_xticks(ticks); ax.set_xticklabels(ticks); ax.set_yticks(ticks); ax.set_yticklabels(ticks)
    ax.minorticks_off()
    ax.text(200, 2.6, "tanh better below line", ha="right", color=INK2, fontsize=8.5)
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Linear-trend RMSE, 1991+ (days, log)")
    ax.set_ylabel("Tanh RMSE, 1991+ (days, log)")
    ax.set_title("(b) Somei-yoshino stations, held-out RMSE")
    ax.legend(fontsize=8.5, loc="center right")
    fig.tight_layout()
    fig.savefig(OUT / "tanh_station_holdout.png")
    plt.close(fig)


def sigmoid_temperature_figure():
    s = pd.read_csv(DATA / "species_piecewise_temperature_scores.csv")
    models = [
        ("linear_march", "Linear March", BLUE),
        ("sigmoid_trend", "One sigmoid", ORANGE),
        ("sigmoid_plus_temp_anomaly", "One sigmoid + temp. anomaly", AQUA),
        ("two_phase_sigmoid", "Two-phase sigmoid", YELLOW),
        ("two_phase_plus_temp_anomaly", "Two-phase + temp. anomaly", MAGENTA),
    ]
    med = s.groupby(["model", "cutoff_year"]).test_rmse_days.median().unstack()
    cutoffs = list(med.columns)
    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    width = 0.15
    x = np.arange(len(cutoffs))
    for i, (m, lab, col) in enumerate(models):
        vals = med.loc[m, cutoffs].to_numpy()
        ax.bar(x + (i - 2) * width, vals, width * 0.88, color=col, label=lab, zorder=2)
        for xi, v in zip(x + (i - 2) * width, vals):
            if v > 15:
                ax.text(xi, v * 1.06, f"{v:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_yscale("log")
    ax.set_yticks([2, 3, 5, 10, 20, 50]); ax.set_yticklabels(["2", "3", "5", "10", "20", "50"]); ax.minorticks_off()
    ax.set_ylim(2, 200)
    ax.set_xticks(x)
    ax.set_xticklabels([f"Train to {c}\n(test {c + 1}–{ {1980: 1994, 1990: 2005, 2005: 2024}[c] })" for c in cutoffs])
    ax.set_ylabel("Median held-out RMSE (days, log scale)")
    ax.legend(fontsize=8.5, ncol=3, loc="upper center")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(OUT / "sigmoid_temperature_holdout.png")
    plt.close(fig)


def loso_ramp_figure():
    s = pd.read_csv(DATA / "loso_species_phase_ramp_scores.csv")
    wide = s.pivot_table(index=["bloom_stage", "assigned_target_taxon", "heldout_station"],
                         columns="model", values="test_rmse_days").reset_index()
    wide["d_pooled"] = wide.phase_ramp - wide.pooled_temp_lat
    wide["d_trend"] = wide.phase_ramp - wide.linear_temp_lat_year
    wide["somei"] = wide.assigned_target_taxon.str.startswith("Somei")
    rng = np.random.default_rng(1)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True)
    for ax, col, title in ((axes[0], "d_pooled", "(a) vs pooled temperature + latitude"),
                           (axes[1], "d_trend", "(b) vs temperature + latitude + year")):
        ax.axhline(0, color=INK2, lw=1)
        for i, stage in enumerate(["First bloom", "Full bloom"]):
            for somei, colr, lab in ((True, BLUE, "Somei-yoshino (17)"), (False, ORANGE, "Ezo-yamazakura (4)")):
                v = wide[(wide.bloom_stage == stage) & (wide.somei == somei)][col]
                ax.scatter(i + rng.uniform(-0.15, 0.15, len(v)), v, s=34, color=colr,
                           edgecolor="white", linewidth=0.8, zorder=3,
                           label=lab if i == 0 else None)
            m = wide[wide.bloom_stage == stage][col].median()
            ax.plot([i - 0.25, i + 0.25], [m, m], color=INK, lw=2, zorder=4)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["First bloom", "Full bloom"])
        ax.set_xlim(-0.6, 1.6)
        ax.set_title(title)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Ramp RMSE − baseline (days)\n(below 0: ramp better)")
    axes[0].legend(fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "loso_phase_ramp.png")
    plt.close(fig)


if __name__ == "__main__":
    kyoto_phase_figure()
    tanh_station_figure()
    sigmoid_temperature_figure()
    loso_ramp_figure()
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))
