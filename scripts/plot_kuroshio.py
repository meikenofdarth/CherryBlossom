"""Figure for H67 (scripts/kuroshio_residual_test.py outputs).

plots/kuroshio/kuroshio_residual_test.png
  (a) Kuroshio index per bloom season, official large-meander periods shaded
  (b) exposed-minus-control bloom residual against the index (full bloom)
  (c) held-out gain: real index against time-shifted placebo indices
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "plots" / "kuroshio"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402  (style and palette)
from kuroshio_residual_test import MEANDERS  # noqa: E402


def main():
    k = pd.read_csv(DATA / "kuroshio_season_index.csv")
    did = pd.read_csv(DATA / "kuroshio_did.csv")
    sm = pd.read_csv(DATA / "kuroshio_summary.csv")
    ho = pd.read_csv(DATA / "kuroshio_holdout.csv")
    pl = pd.read_csv(DATA / "kuroshio_placebo.csv")

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), layout="constrained",
                             gridspec_kw={"width_ratios": [1.3, 1, 1]})
    ax = axes[0]
    for a, b in MEANDERS:
        ax.axvspan(int(a[:4]) + (int(a[5:]) - 1) / 12, int(b[:4]) + int(b[5:]) / 12, color="#f2f2f2", lw=0, zorder=0)
    ax.plot(k.season, k.lat_mean, "o-", ms=3.5, lw=1.4, color=pp.BLUE, zorder=3)
    ax.axhline(32, color=pp.INK2, lw=1, ls=":")
    ax.invert_yaxis()
    ax.set_xlabel("Bloom season (Dec–Mar mean)")
    ax.set_ylabel("Southernmost Kuroshio latitude off Tokai (°N)\n(down = further south)")
    ax.set_title("(a) Kuroshio path each winter\n(grey: official large-meander periods)")

    ax = axes[1]
    for stage, col in (("first", pp.BLUE), ("full", pp.ORANGE)):
        d = did[(did.stage == stage) & (did.group == "exposed") & (did.outcome == "resid")]
        m = d.merge(k[["season", "K_lat"]], on="season").dropna()
        r = sm[(sm.stage == stage) & (sm.group == "exposed") & (sm.outcome == "resid") & (sm.predictor == "K_lat")].iloc[0]
        ax.scatter(m.K_lat, m.d, s=22, color=col, edgecolor="white", linewidth=0.6, zorder=3,
                   label=f"{stage.capitalize()} bloom: {r.slope:+.2f} d/SD [{r.ci_low:+.2f}, {r.ci_high:+.2f}]")
        g = np.linspace(m.K_lat.min(), m.K_lat.max(), 10)
        ax.plot(g, m.d.mean() + r.slope * (g - m.K_lat.mean()), color=col, lw=1.6)
    ax.axhline(0, color=pp.INK2, lw=1)
    ax.set_xlabel("Kuroshio index (SD; + = more meander-like)")
    ax.set_ylabel("Exposed minus control stations:\nbloom date the model misses (days)")
    ax.set_title("(b) 9 Pacific-coast stations vs the rest,\none point per season")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17))

    ax = axes[2]
    bins = np.linspace(min(pl.median_diff.min(), ho["diff"].min()) - 0.02, max(pl.median_diff.max(), 0.05), 30)
    for stage, col in (("first", pp.BLUE), ("full", pp.ORANGE)):
        q = pl[pl.stage == stage]
        real = ho[ho.stage == stage]["diff"].median()
        ax.hist(q.median_diff, bins=bins, color=col, alpha=0.45, label=f"{stage.capitalize()}: time-shifted index")
        ax.axvline(real, color=col, lw=2.2,
                   label=f"{stage.capitalize()}: real ({real:+.2f}; {np.mean(q.median_diff <= real):.1%} of shifts as good)")
    ax.axvline(0, color=pp.INK2, lw=1)
    ax.set_xlabel("Median change in held-out RMSE, 2001–2024 (days)")
    ax.set_ylabel("Number of time-shifted indices")
    ax.set_title("(c) Exploratory: held-out gain vs\nindices shifted out of step with the years")
    ax.legend(fontsize=7.8, loc="upper center", bbox_to_anchor=(0.5, -0.17))
    out = OUT / "kuroshio_residual_test.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
