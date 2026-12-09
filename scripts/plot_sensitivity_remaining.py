"""Figure for H69-H71: which explanations reproduce the stronger spring response?

plots/window_sensitivity/sensitivity_explanations.png
Average over station groups of the trend in sensitivity across five-year pieces.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402

ROWS = [("obs", "Observed bloom dates", pp.INK, "Observed"),
        ("clean", "  without pieces holding a station-record break", pp.INK, "Observed"),
        ("iv", "  spring temperature from neighbouring stations", pp.INK, "Observed"),
        ("fixed", "Heat sum, fixed requirement", pp.ORANGE, "Model"),
        ("chill", "Heat sum, requirement falls with winter chill", pp.BLUE, "Model"),
        ("photo_chill", "  + day length", pp.BLUE, "Model"),
        ("sigmoid", "  S-shaped temperature response", pp.BLUE, "Model"),
        ("base0", "  base temperature 0 °C", pp.BLUE, "Model")]


def main():
    r = pd.read_csv(ROOT / "data" / "sensitivity_remaining_tests.csv")
    c = pd.read_csv(ROOT / "data" / "sensitivity_chill_tests.csv")
    c = c[c.group == "average"].assign(variant=lambda d: d.quantity.str.replace("trend_", ""), trend=lambda d: d.value)
    t = pd.concat([r[r.group == "average"], c[c.variant.isin(["fixed", "chill"])]])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), layout="constrained", sharey=True)
    y = np.arange(len(ROWS))[::-1]
    for ax, stage, tag in zip(axes, ("first", "full"), "ab"):
        s = t[t.stage == stage].set_index("variant")
        obs = s.loc["obs"]
        ax.axvspan(obs.ci_low, obs.ci_high, color=pp.INK, alpha=0.08, lw=0)
        for yy, (v, lab, col, kind) in zip(y, ROWS):
            d = s.loc[v]
            ax.errorbar(d.trend, yy, xerr=[[d.trend - d.ci_low], [d.ci_high - d.trend]], fmt="o", ms=7,
                        color=col, mfc=col if kind == "Observed" else "white", elinewidth=1.3, capsize=2.5)
        ax.axvline(0, color=pp.INK2, lw=1)
        ax.set_yticks(y)
        ax.set_yticklabels([lab for _, lab, _, _ in ROWS])
        ax.set_title(f"({tag}) {stage.capitalize()} bloom")
    fig.supxlabel("Change in sensitivity per decade (days per °C; − = stronger response)", fontsize=10)
    fig.suptitle("Trend in the spring-temperature response, average of station groups (95% intervals; "
                 "shading: observed)", fontsize=11)
    out = ROOT / "plots" / "window_sensitivity" / "sensitivity_explanations.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
