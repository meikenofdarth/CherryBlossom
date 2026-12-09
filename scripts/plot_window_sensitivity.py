"""Figure for H68 (scripts/window_sensitivity.py outputs).

plots/window_sensitivity/window_sensitivity.png
  (a, b) bloom sensitivity to spring temperature in each 5-year piece (points with
         95% intervals) and in sliding 5-year windows (lines), warm and cold stations,
         first and full bloom
  (c) trend in sensitivity per decade by station group, for 4-, 5- and 6-year pieces
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "plots" / "window_sensitivity"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402  (style and palette)

COLS = {"warm": pp.ORANGE, "middle": "#a8a8a8", "cold": pp.BLUE}
LABS = {"warm": "Warm stations (winter ≥ 7 °C)", "middle": "Other stations", "cold": "Cold stations (winter < 3 °C)"}


def main():
    pc0 = pd.read_csv(DATA / "window_sensitivity_pieces.csv")
    tr0 = pd.read_csv(DATA / "window_sensitivity_trends.csv")
    pc, tr = pc0[pc0.f_window == "station_mean"], tr0[tr0.f_window == "station_mean"]
    sl = pd.read_csv(DATA / "window_sensitivity_sliding.csv")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.9), layout="constrained", gridspec_kw={"width_ratios": [1.2, 1.2, 1]})
    for ax, stage in zip(axes[:2], ("first", "full")):
        for g, off in (("cold", -0.6), ("middle", 0.0), ("warm", 0.6)):
            s = sl[(sl.stage == stage) & (sl.group == g)]
            ax.plot(s.mid, s.beta_F, color=COLS[g], lw=1.1, alpha=0.6 if g != "middle" else 0.8, zorder=2)
            if g == "middle":
                continue
            p = pc[(pc.stage == stage) & (pc.group == g) & (pc.length == 5)]
            ax.errorbar(p.mid + off, p.beta_F, yerr=[p.beta_F - p.beta_F_lo, p.beta_F_hi - p.beta_F], fmt="o", ms=5,
                        color=COLS[g], ecolor=COLS[g], elinewidth=1.1, capsize=2, mec="white", mew=0.7, zorder=3,
                        label=LABS[g])
            t = tr[(tr.stage == stage) & (tr.group == g) & (tr.length == 5) & (tr.model == "F")].iloc[0]
            w = np.isfinite(p.beta_F)
            xm = p.mid[w].mean()
            xs = np.array([p.mid.min(), p.mid.max()])
            ax.plot(xs, p.beta_F[w].mean() + t.trend_per_decade * (xs - xm) / 10, color=COLS[g], lw=2, ls="--", zorder=4)
        ax.plot([], [], color="#a8a8a8", lw=1.1, label="Other stations (sliding windows)")
        ax.axhline(0, color=pp.INK2, lw=1)
        ax.set_xlabel("Year (middle of 5-year piece)")
        ax.set_ylabel("Days of bloom change per °C\nof spring warmth (− = earlier)")
        ax.set_title(f"({'a' if stage == 'first' else 'b'}) {stage.capitalize()} bloom: sensitivity in each 5-year piece\n"
                     "(points: pieces, 95% intervals; thin lines: sliding; dashed: trend)")
        ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)

    ax = axes[2]
    t = tr[(tr.model == "F") & tr.group.isin(["warm", "middle", "cold"])]
    groups = ["cold", "middle", "warm"]
    x = np.arange(len(groups))
    tp = tr0[(tr0.model == "F") & (tr0.f_window == "piece_mean")]
    for i, (stage, L) in enumerate([("first", 4), ("first", 5), ("first", 6), ("first", "c"),
                                    ("full", 4), ("full", 5), ("full", 6), ("full", "c")]):
        if L == "c":
            d = tp[(tp.stage == stage) & (tp.length == 5)].set_index("group").loc[groups]
            xs = x + (i - 3.5) * 0.1
            ax.errorbar(xs, d.trend_per_decade, yerr=[d.trend_per_decade - d.ci_low, d.ci_high - d.trend_per_decade],
                        fmt="D", ms=5, color=pp.YELLOW, mfc=pp.YELLOW if stage == "first" else "white",
                        elinewidth=1, capsize=2,
                        label=f"{stage.capitalize()} bloom, 5-year, window re-centred per piece")
            continue
        d = t[(t.stage == stage) & (t.length == L)].set_index("group").loc[groups]
        xs = x + (i - 3.5) * 0.1
        ax.errorbar(xs, d.trend_per_decade, yerr=[d.trend_per_decade - d.ci_low, d.ci_high - d.trend_per_decade],
                    fmt="o" if stage == "first" else "s", ms=5, color=pp.INK,
                    mfc=pp.INK if stage == "first" else "white", elinewidth=1, capsize=2,
                    alpha=1.0 if L == 5 else 0.4, label=f"{stage.capitalize()} bloom, {L}-year pieces")
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels(["Cold stations", "Other stations", "Warm stations"])
    ax.set_ylabel("Change in sensitivity per decade\n(days per °C; + = weaker response)")
    ax.set_title("(c) Trend in sensitivity across pieces\n(95% station-bootstrap intervals)")
    ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    out = OUT / "window_sensitivity.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
