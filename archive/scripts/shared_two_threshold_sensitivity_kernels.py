"""Finite-difference daily sensitivities from a shared two-threshold law."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fit_daily_thermal_response import (  # noqa: E402
    fit_law, records_by_stage, thresholds,
)
from fit_shared_two_threshold_model import tag, stage_thresholds  # noqa: E402
from thermal_sensitivity_kernels import crossing_offset  # noqa: E402

OUT = ROOT / "data/shared_two_threshold_sensitivity_kernels.csv"
DELTA_C = 0.1
TRAIN_END, TEST_START, TEST_END = 1990, 1991, 2005
LAW = "q10_exponential"


def main():
    stages = records_by_stage()
    records = stages["First bloom"] + stages["Full bloom"]
    train = [r for r in records if r["year"] <= TRAIN_END]
    model = fit_law(tag(train))[LAW]
    site_thresholds, _ = stage_thresholds(model, train)
    raw = []
    for record in records:
        if not TEST_START <= record["year"] <= TEST_END:
            continue
        threshold = site_thresholds.get(record["station"], {}).get(record["stage"])
        if threshold is None:
            continue
        temps = record["temps"].copy()
        base, begin = crossing_offset(model, record, threshold, temps)
        if not np.isfinite(base):
            continue
        for index in range(begin, len(temps)):
            altered = temps.copy()
            altered[index] += DELTA_C
            changed, _ = crossing_offset(model, record, threshold, altered)
            day = pd.Timestamp(record["dates"][index])
            raw.append({"station": record["station"], "year": record["year"],
                        "stage": record["stage"], "month": day.month, "day": day.day,
                        "sensitivity_days_per_c": (changed-base)/DELTA_C if np.isfinite(changed) else np.nan,
                        "response_law": LAW, "model_start": model["start"]})
    daily = pd.DataFrame(raw)
    keys = ["station", "year", "month", "day"]
    wide = daily.pivot(index=keys, columns="stage", values="sensitivity_days_per_c").reset_index()
    wide["Duration"] = wide["Full bloom"] - wide["First bloom"]
    long = wide.melt(id_vars=keys, value_vars=["First bloom", "Full bloom", "Duration"],
                     var_name="outcome", value_name="sensitivity_days_per_c")
    summary = (long.groupby(["station", "outcome", "month", "day"], as_index=False)
               .agg(sensitivity_days_per_c=("sensitivity_days_per_c", "mean"),
                    n_years=("year", "nunique")))
    summary["test_period"] = f"{TEST_START}-{TEST_END}"
    summary["training_end_year"] = TRAIN_END
    summary["response_law"] = LAW
    summary["threshold_order_enforced"] = True
    summary.to_csv(OUT, index=False)
    dur = summary[summary.outcome.eq("Duration")]["sensitivity_days_per_c"]
    print(f"Kernel station/outcome groups: {summary.groupby(['station','outcome']).ngroups}")
    print(f"Mean absolute duration sensitivity: {dur.abs().mean():.4f} days/C")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
