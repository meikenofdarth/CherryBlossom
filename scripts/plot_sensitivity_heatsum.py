"""Figure for H69: observed vs heat-sum-expected trend in bloom sensitivity.

plots/window_sensitivity/sensitivity_heatsum.png
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import plot_piecewise_results as pp  # noqa: E402

OUT = ROOT / "plots" / "window_sensitivity"
QTY = [("trend_beta", "Observed (5-year pieces)", pp.INK),
       ("trend_S_pred", "Heat-sum expectation", pp.ORANGE),
       ("trend_S_temp_only", "  from warmer spring curve only", pp.YELLOW),
       ("trend_S_timing_only", "  from earlier bloom only", pp.BLUE)]
GROUPS = [("cold", "Cold stations"), ("middle", "Other stations"), ("warm", "Warm stations"), ("pooled", "Average of groups")]


def main():
    t = pd.read_csv(ROOT / "data" / "sensitivity_heatsum_tests.csv")
    t = t[t.variant == "primary"]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), layout="constrained", sharey=True)
    for ax, stage, tag in zip(axes, ("first", "full"), "ab"):
        x = np.arange(len(GROUPS))
        for i, (q, lab, col) in enumerate(QTY):
            d = t[(t.stage == stage) & (t.quantity == q)].set_index("group").loc[[g for g, _ in GROUPS]]
            xs = x + (i - 1.5) * 0.17
            ax.errorbar(xs, d.value, yerr=[d.value - d.ci_low, d.ci_high - d.value], fmt="o", ms=7 if i < 2 else 5,
                        color=col, mfc=col if i < 2 else "white", elinewidth=1.3, capsize=2.5, label=lab)
        ax.axhline(0, color=pp.INK2, lw=1)
        ax.set_xticks(x)
        ax.set_xticklabels([l for _, l in GROUPS])
        ax.set_title(f"({tag}) {stage.capitalize()} bloom")
        ax.set_ylabel("Change in sensitivity per decade\n(days per °C; − = stronger response)")
    fig.legend(*axes[0].get_legend_handles_labels(), fontsize=9, loc="outside lower center", ncol=4)
    fig.suptitle("Bloom became more sensitive to spring warmth; a simple heat sum expects the opposite", fontsize=12)
    out = OUT / "sensitivity_heatsum.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
