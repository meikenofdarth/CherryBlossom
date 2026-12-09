"""Figure for H66 (scripts/duration_mechanism.py outputs).

plots/duration/duration_mechanism.png
  (a) per-station slopes: pre-bloom warmth alone, warmth after first bloom,
      and pre-bloom warmth once after-bloom warmth is held fixed
  (b) exploratory: lengthening by Feb-to-bloom warmth against station winter temperature
  (c) held-out last 15 seasons: RMSE with and without the two temperatures
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "plots" / "duration"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402  (style and palette)
import duration_mechanism as dm  # noqa: E402


def main():
    st = pd.read_csv(DATA / "duration_mechanism_station.csv").query("variant == 'primary_after4'")
    sm = pd.read_csv(DATA / "duration_mechanism_summary.csv").query("variant == 'primary_after4'").set_index("quantity")
    sp = pd.read_csv(DATA / "duration_mechanism_split.csv")
    rng = np.random.default_rng(dm.SEED)
    p = pd.read_csv(DATA / "duration_mechanism_panel.csv")
    ho, _ = dm.holdout(p, "T_after4", rng)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), gridspec_kw={"width_ratios": [1.15, 1, 0.9]},
                             layout="constrained")
    ax = axes[0]
    items = [("T1_pre", "Warmth Nov → first bloom\n(on its own)", pp.ORANGE),
             ("T2_after", "Warmth in 4 days\nafter first bloom", pp.BLUE),
             ("T4_pre_adjusted", "Warmth Nov → first bloom,\nafter-bloom warmth held fixed", pp.YELLOW)]
    for i, (q, lab, col) in enumerate(items):
        v = st[q].to_numpy()
        ax.scatter(i + rng.uniform(-0.17, 0.17, len(v)), v, s=20, color=col, alpha=0.8, edgecolor="white",
                   linewidth=0.5, zorder=3)
        ax.errorbar(i, sm.loc[q, "median"], yerr=[[sm.loc[q, "median"] - sm.loc[q, "ci_low"]],
                                                  [sm.loc[q, "ci_high"] - sm.loc[q, "median"]]],
                    fmt="_", ms=26, mew=2.5, color=pp.INK, elinewidth=1.6, capsize=5, zorder=4)
        ax.text(i + 0.22, sm.loc[q, "median"], f"{sm.loc[q, 'median']:+.2f}", va="center", fontsize=9, color=pp.INK)
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.set_xticks(range(3))
    ax.set_xticklabels([x[1] for x in items], fontsize=8.5)
    ax.set_ylabel("Change in bloom duration (days per °C)")
    ax.set_title("(a) Station slopes (dots) and medians with 95% intervals\n"
                 "Holding after-bloom warmth fixed does not shrink the pre-bloom effect")

    ax = axes[1]
    cols = {"cold": pp.BLUE, "middle": "#a8a8a8", "warm": pp.ORANGE}
    labs = {"cold": "Cold stations (winter < 3 °C)", "middle": "Other stations",
            "warm": "Warm stations (winter ≥ 7 °C)"}
    for g in ("middle", "cold", "warm"):
        d = sp[sp.group == g]
        ax.scatter(d.mean_T_winter, d.b_late, s=30, color=cols[g], edgecolor="white", linewidth=0.6,
                   label=labs[g], zorder=3)
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.set_xlabel("Station mean Dec–Jan temperature (°C)")
    ax.set_ylabel("Change in duration per °C warmer\nFebruary → first bloom (days)")
    ax.set_title("(b) Exploratory: where warmth before bloom\nlengthens flowering")
    ax.legend(fontsize=8, loc="upper left")

    ax = axes[2]
    lim = [0, np.ceil(max(ho.year_only.max(), ho.year_T_pre_T_after.max()))]
    ax.plot(lim, lim, color=pp.INK2, lw=1, ls="--", zorder=1)
    ax.scatter(ho.year_only, ho.year_T_pre_T_after, s=24, color=pp.BLUE, edgecolor="white", linewidth=0.6, zorder=3)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal")
    ax.set_xlabel("Held-out RMSE, trend only (days)")
    ax.set_ylabel("Held-out RMSE, trend + two temperatures (days)")
    ax.set_title(f"(c) Last 15 seasons held out: better at\n{(ho['diff'] < 0).sum()}/{len(ho)} stations "
                 f"(median {ho['diff'].median():+.2f} days)")
    ax.text(lim[1] * 0.97, lim[1] * 0.05, "below line: temperatures help", ha="right", fontsize=8.5, color=pp.INK2)
    out = OUT / "duration_mechanism.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
