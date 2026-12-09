"""Figure for the Kyoto cycle check (research log H64).

Reads data/kyoto_spectrum_cycles*.csv from scripts/kyoto_spectrum_cycles.py
and writes plots/piecewise/kyoto_spectrum_cycles.png.
(a) Lomb-Scargle spectrum of 812-1829 bloom dates with the global 95%
    thresholds of the three nulls; (b) the dates with a 50-year smoothing
    and the best-fitting sinusoid at the peak period.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402  (style and palette)
from kyoto_algorithm1_phases import load_aono, smooth  # noqa: E402
from kyoto_spectrum_cycles import window, HINGE  # noqa: E402


def main():
    spec = pd.read_csv(DATA / "kyoto_spectrum_cycles.csv")
    sm = pd.read_csv(DATA / "kyoto_spectrum_cycles_summary.csv")
    win = "primary_812_1829"
    s, m = spec[spec.window == win], sm[sm.window == win].set_index("null")
    year, doy = load_aono()
    t, x = window(year, doy, win)
    period = m.loc["N1_white", "peak_period"]

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1, 1.35]})
    ax.plot(s.period, s.power, color=pp.INK, lw=1.6, label="Kyoto, 812–1829")
    lines = [("N1_white", pp.BLUE, "Shuffled years"), ("N2_red", pp.ORANGE, "Year-to-year memory (AR1)"),
             ("N3_powerlaw", pp.AQUA, "Century-scale memory (power law)")]
    for nn, col, lab in lines:
        ax.axhline(m.loc[nn, "global_95_threshold"], color=col, lw=1.4, ls="--",
                   label=f"{lab}: p = {m.loc[nn, 'global_p']:.3f}")
    ax.set_xscale("log")
    ticks = [20, 50, 100, round(period), 500]
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(k) for k in ticks])
    ax.minorticks_off()
    ax.set_xlabel("Period (years)")
    ax.set_ylabel("Normalised power")
    ax.set_title("(a) Spectrum and 95% noise thresholds (dashed)")
    ax.legend(fontsize=8.3, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)

    grid, sm50, _ = smooth(t, x + doy[year < HINGE].mean(), 50)
    mu = doy[year < HINGE].mean()
    X = np.column_stack([np.ones_like(t), np.cos(2 * np.pi * t / period), np.sin(2 * np.pi * t / period)])
    b, *_ = np.linalg.lstsq(X, x, rcond=None)
    g = np.arange(812, HINGE)
    sine = mu + b[0] + b[1] * np.cos(2 * np.pi * g / period) + b[2] * np.sin(2 * np.pi * g / period)
    bx.plot(t, x + mu, "o", ms=2.2, color="#b5b5b5", label="Observed")
    bx.plot(grid, sm50, color=pp.BLUE, lw=1.8, label="Smoothed (50-yr scale)")
    bx.plot(g, sine, color=pp.ORANGE, lw=1.8, label=f"{period:.0f}-yr sinusoid (±{np.hypot(b[1], b[2]):.1f} days)")
    bx.set_ylim(mu - 9, mu + 11)
    bx.set_xlabel("Year (CE)")
    bx.set_ylabel("Full-bloom DOY")
    bx.set_title("(b) Bloom dates before 1830")
    bx.legend(fontsize=8.3, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
    fig.tight_layout()
    out = pp.OUT / "kyoto_spectrum_cycles.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
