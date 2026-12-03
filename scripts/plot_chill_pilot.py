"""Figures for the chill-threshold study.

Default: pilot (outputs of chill_threshold_pilot.py) -> plots/chill_pilot/.
`--full`: full network (outputs of chill_threshold_full.py) -> plots/chill_full/.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FULL = "--full" in sys.argv
PREFIX = "chill_full" if FULL else "chill_pilot"
OUT = ROOT / "plots" / PREFIX
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402
from chill_threshold_pilot import build_panel, add_forcing, fit_linear  # noqa: E402
if FULL:
    from chill_threshold_full import load_daily_full  # noqa: E402
    cp.load_daily = load_daily_full

BLUE, ORANGE, AQUA, MAGENTA = "#257de0", "#f47230", "#00b894", "#ee7fac"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10.5, "axes.edgecolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def main():
    sl = pd.read_csv(DATA / f"{PREFIX}_station_slopes.csv")
    sw = pd.read_csv(DATA / f"{PREFIX}_switch.csv")
    sc = pd.read_csv(DATA / f"{PREFIX}_scores.csv")
    s = sl[(sl.stage == "first") & (sl.variant == "primary")].sort_values("mean_Tw")
    s1 = sw[(sw.stage == "first") & (sw.variant == "primary") & (sw.estimate.str.startswith("S1"))].iloc[0]
    s2 = sw[(sw.stage == "first") & (sw.variant == "primary") & (sw.estimate.str.startswith("S2"))].iloc[0]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2 if not FULL else 5.2), gridspec_kw={"width_ratios": [1.1, 1.1, 1]})
    # (a) station slopes
    ax = axes[0]
    ax.axhline(0, color=INK2, lw=1)
    ax.axvspan(s1.ci_low, s1.ci_high, color="#e9f1fb", lw=0, zorder=0)
    ax.errorbar(s.mean_Tw, s.beta_W, yerr=1.96 * s.se_W, fmt="o", ms=6, color=BLUE, ecolor="#9dc8f7",
                elinewidth=1.5, capsize=0, mec="white", mew=1)
    w = 1 / s.se_W ** 2
    b = np.polyfit(s.mean_Tw, s.beta_W, 1, w=np.sqrt(w))
    xx = np.linspace(s.mean_Tw.min() - 0.3, s.mean_Tw.max() + 0.3, 50)
    ax.plot(xx, np.polyval(b, xx), color=INK, lw=1.5)
    named = ("Kagoshima", "Miyazaki", "Shizuoka", "Kyoto", "Nagano", "Aomori", "Iwamizawa", "Fukuoka")
    if FULL:
        named = tuple(s.nlargest(3, "beta_W").station) + (s.nsmallest(1, "beta_W").station.iloc[0], "Kyoto", "Tokyo")
    for _, r in s.iterrows():
        if r.station in named:
            off = {"Shizuoka": (-48, 6), "Kagoshima": (6, -12), "Kyoto": (6, -12), "Tokyo": (-38, 8),
                   "Matsumoto": (-20, -16)}.get(r.station, (5, 4))
            ax.annotate(r.station, (r.mean_Tw, r.beta_W), xytext=off, textcoords="offset points", fontsize=8, color=INK2)
    ax.set_xlabel("Station mean Dec–Jan temperature (°C)")
    ax.set_ylabel("Winter-temperature effect β_W (days/°C)")
    ax.set_title(f"(a) Station effects; zero crossing {s1.value_c:.1f} °C\n(95% interval {s1.ci_low:.1f}–{s1.ci_high:.1f}, shaded)")

    # (b) pooled hinge: partial residual vs season Tw
    panel, series = build_panel("first", 12)
    mean_doy = panel.groupby("station").D.mean()
    df = add_forcing(panel, series, mean_doy).dropna(subset=["F"])
    f = fit_linear(df, "M2")
    stations = f["stations"]
    b = f["b"]
    a_s = dict(zip(stations, b[:len(stations)]))
    bF, b1, b2 = b[len(stations)], b[-2], b[-1]
    th = f["theta"]
    part = df.D - df.station.map(a_s) - bF * df.F
    part = part - np.mean(part) + 0
    warm = df.station.map(s.set_index("station").mean_Tw) >= 7
    ax = axes[1]
    ax.plot(df.Tw[~warm], part[~warm], "o", ms=2.5, color="#b5b5b5", label="Stations < 7 °C")
    ax.plot(df.Tw[warm], part[warm], "o", ms=2.8, color=ORANGE, alpha=0.7, label="Stations ≥ 7 °C")
    xx = np.linspace(df.Tw.min(), df.Tw.max(), 200)
    hinge = b1 * xx + b2 * np.maximum(0, xx - th)
    off = np.mean(part) - np.mean(b1 * df.Tw + b2 * np.maximum(0, df.Tw - th))
    ax.plot(xx, hinge + off, color=INK, lw=2, label=f"Hinge fit: {b1:+.2f} then {b1 + b2:+.2f} d/°C")
    ax.axvline(th, color=INK2, ls=":", lw=1)
    ax.axvspan(s2.ci_low, s2.ci_high, color="#fde3d6", lw=0, zorder=0)
    ax.set_xlabel("Season Dec–Jan mean temperature (°C)")
    ax.set_ylabel("First bloom, after station & forcing (days)")
    ax.set_title(f"(b) Pooled hinge: switch at {th:.2f} °C\n(95% interval {s2.ci_low:.2f}–{s2.ci_high:.2f}, shaded)")
    ax.legend(fontsize=8, loc="upper left")

    # (c) warm-winter holdout per station
    ax = axes[2]
    v = sc[(sc.stage == "first") & (sc.variant == "primary") & (sc.split == "warm20")]
    p = v.pivot_table(index="station", columns="model", values="rmse")
    p = p.loc[s.station[s.station.isin(p.index)]]
    if FULL:  # warm stations only; 80 rows would not be readable
        p = p.loc[[st for st in p.index if s.set_index("station").mean_Tw[st] >= 7]]
    y = np.arange(len(p))
    ax.hlines(y, p[["M0", "M2"]].min(axis=1), p[["M0", "M2"]].max(axis=1), color="#d0d0d0", lw=2)
    ax.plot(p.M0, y, "o", color="#9a9a9a", ms=6, label="M0 forcing only")
    ax.plot(p.M2, y, "o", color=ORANGE, ms=6, label="M2 + winter hinge")
    ax.plot(p.M3, y, "D", color=AQUA, ms=4.5, label="M3 chill–forcing")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{st} ({t:.1f})" for st, t in zip(p.index, s.set_index("station").loc[p.index].mean_Tw)], fontsize=8)
    ax.set_xlabel("Held-out RMSE, warmest 20% of winters (days)")
    ax.set_title("(c) Warm-winter holdout, first bloom\n(" + ("stations with mean winter ≥ 7 °C" if FULL else "station") + ", mean winter °C)")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(OUT / ("chill_threshold_full.png" if FULL else "chill_threshold_pilot.png"))
    plt.close(fig)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
