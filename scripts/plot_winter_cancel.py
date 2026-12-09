"""Figures for H65 (scripts/winter_cancel_whatif.py outputs).

plots/chill_full/winter_cancel.png
  (a, b) station maps: share of winters above the switch, 1953-1987 vs 1988-2024
  (c) warm vs cold stations: observed bloom trend split into spring and winter parts
  (d) per-station trend of bloom date not explained by spring temperature (M0 residual)
plots/chill_full/winter_whatif.png
  (a) predicted change in bloom date under +1/+2/+3 C, against station winter temperature
  (b) map of the +2 C change with the winter switch
First bloom, primary variant.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "plots" / "chill_full"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402  (style and palette)

STAGE, VARIANT = "first", "primary"
CMAP = "Blues"


def map_axes(ax):
    ax.set_aspect(1 / np.cos(np.radians(36)))
    ax.set_xlim(127.5, 146)
    ax.set_ylim(29.5, 46)
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")


def cancel_figure():
    st = pd.read_csv(DATA / "winter_cancel_station.csv")
    st = st[(st.stage == STAGE) & (st.variant == VARIANT)]
    sm = pd.read_csv(DATA / "winter_cancel_summary.csv")
    sm = sm[(sm.stage == STAGE) & (sm.variant == VARIANT)].set_index(["quantity", "group"])
    theta = pd.read_csv(DATA / "winter_cancel_fits.csv").query("stage == @STAGE and variant == @VARIANT").theta.iloc[0]

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 11), layout="constrained")
    for ax, col, title in ((axes[0, 0], "share_above_theta_early", "(a) 1953–1987"),
                           (axes[0, 1], "share_above_theta_late", "(b) 1988–2024")):
        d = st.dropna(subset=[col])
        sc = ax.scatter(d.longitude, d.latitude, c=100 * d[col], cmap=CMAP, vmin=0, vmax=100, s=46,
                        edgecolor=pp.INK2, linewidth=0.6, zorder=3)
        map_axes(ax)
        ax.set_title(f"{title}: % of winters above {theta:g} °C")
    cb = fig.colorbar(sc, ax=axes[0, :], shrink=0.8, pad=0.02)
    cb.set_label(f"% of winters with Dec–Jan mean above {theta:g} °C")

    ax = axes[1, 0]
    parts = [("trend_obs", "Observed trend", pp.INK), ("spring_part", "Spring-warming part", pp.BLUE),
             ("winter_part", "Winter-warming part", pp.ORANGE)]
    x = np.arange(2)
    for i, (q, lab, col) in enumerate(parts):
        vals = [sm.loc[(q, g), "median"] for g in ("cold", "warm")]
        lo = [sm.loc[(q, g), "ci_low"] for g in ("cold", "warm")]
        hi = [sm.loc[(q, g), "ci_high"] for g in ("cold", "warm")]
        xs = x + (i - 1) * 0.26
        ax.bar(xs, vals, 0.23, color=col, label=lab, zorder=2)
        ax.errorbar(xs, vals, yerr=[np.subtract(vals, lo), np.subtract(hi, vals)], fmt="none",
                    ecolor=pp.INK2, elinewidth=1.1, capsize=3, zorder=3)
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels([f"Cold stations (n={int(sm.n_cold.iloc[0])})\nwinter below 3 °C",
                        f"Warm stations (n={int(sm.n_warm.iloc[0])})\nwinter 7 °C or above"])
    ax.set_ylabel("Change in bloom date (days per decade)")
    ax.set_title("(c) Bloom trend split into spring and winter parts\n(medians, 95% bootstrap intervals)")
    ax.legend(fontsize=8.5, loc="upper left")

    ax = axes[1, 1]
    cols = {"cold": pp.BLUE, "middle": "#a8a8a8", "warm": pp.ORANGE}
    labs = {"cold": "Cold stations", "middle": "Other stations", "warm": "Warm stations"}
    for g in ("middle", "cold", "warm"):
        d = st[st.group == g]
        ax.scatter(d.mean_Tw, d.resid_M0, s=34, color=cols[g], edgecolor="white", linewidth=0.7,
                   label=labs[g], zorder=3)
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.axvline(theta, color=pp.INK2, lw=1, ls=":")
    ax.text(theta + 0.15, ax.get_ylim()[1] * 0.92, f"switch {theta:g} °C", color=pp.INK2, fontsize=8.5)
    ax.set_xlabel("Station mean Dec–Jan temperature (°C)")
    ax.set_ylabel("Trend not explained by spring temperature\n(days per decade; + = later)")
    ax.set_title("(d) Leftover bloom trend after spring warming, per station")
    ax.legend(fontsize=8.5, loc="upper left")
    out = OUT / "winter_cancel.png"
    fig.savefig(out)
    print(out)


def whatif_figure():
    wi = pd.read_csv(DATA / "winter_whatif_station.csv")
    wi = wi[(wi.stage == STAGE) & (wi.variant == VARIANT)]
    theta = pd.read_csv(DATA / "winter_cancel_fits.csv").query("stage == @STAGE and variant == @VARIANT").theta.iloc[0]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    for d, col in ((1.0, pp.BLUE), (2.0, pp.ORANGE), (3.0, pp.AQUA)):
        g = wi[wi.delta == d].sort_values("mean_Tw")
        ext = g.share_beyond_observed_Tw > 0.5
        ax.scatter(g.mean_Tw[~ext], g.M2_change[~ext], s=26, color=col, edgecolor="white", linewidth=0.6,
                   label=f"+{d:g} °C, with winter switch", zorder=3)
        ax.scatter(g.mean_Tw[ext], g.M2_change[ext], s=26, facecolor="white", edgecolor=col, linewidth=1.3, zorder=3)
        ax.axhline(g.M0_change.iloc[0], color=col, lw=1.3, ls="--", label=f"+{d:g} °C, spring warming only")
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.axvline(theta, color=pp.INK2, lw=1, ls=":")
    ax.set_xlabel("Station mean Dec–Jan temperature today (°C)")
    ax.set_ylabel("Predicted change in first-bloom date (days)")
    ax.set_title("(a) Predicted change under uniform warming\n(hollow: most warmed winters beyond any observed)")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)

    g = wi[wi.delta == 2.0]
    sc = bx.scatter(g.longitude, g.latitude, c=-g.M2_change, cmap=CMAP, vmin=0, vmax=np.ceil(-g.M2_change.min()),
                    s=46, edgecolor=pp.INK2, linewidth=0.6, zorder=3)
    map_axes(bx)
    cb = fig.colorbar(sc, ax=bx, shrink=0.85, pad=0.02)
    cb.set_label("Days earlier at +2 °C")
    bx.set_title(f"(b) +2 °C: days earlier with the winter switch\n(spring warming alone: "
                 f"{-g.M0_change.iloc[0]:.1f} days at every station)")
    fig.tight_layout()
    out = OUT / "winter_whatif.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    cancel_figure()
    whatif_figure()
