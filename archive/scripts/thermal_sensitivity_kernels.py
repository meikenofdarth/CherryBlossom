"""Estimate out-of-fold daily temperature sensitivity kernels for bloom dates."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fit_daily_thermal_response import (  # noqa: E402
    fit_law, rate_values, records_by_stage, start_index, thresholds,
)

OUT = ROOT / "data/thermal_sensitivity_kernels.csv"
DELTA_C = .1
TEST_START, TEST_END = 1991, 2005


def crossing_offset(model, record, threshold, temps):
    begin = start_index(record, model["start"])
    rates = rate_values(model, temps[begin:])
    cumulative = np.cumsum(rates)
    crossed = np.flatnonzero(cumulative >= threshold)
    if not len(crossed):
        return np.nan, begin
    ix = int(crossed[0])
    before = cumulative[ix - 1] if ix else 0.
    fraction = (threshold - before) / rates[ix]
    return ix + fraction, begin


def main():
    by_stage = records_by_stage()
    raw = []
    for stage, records in by_stage.items():
        train = [r for r in records if r["year"] <= 1990]
        test = [r for r in records if TEST_START <= r["year"] <= TEST_END]
        model = fit_law(train)["q10_exponential"]
        local_f, _ = thresholds(model, train)
        for record in test:
            threshold = local_f.get(record["station"])
            if threshold is None:
                continue
            temps = record["temps"].copy()
            base, begin = crossing_offset(model, record, threshold, temps)
            if not np.isfinite(base):
                continue
            for index in range(begin, len(temps)):
                perturbed = temps.copy()
                perturbed[index] += DELTA_C
                changed, _ = crossing_offset(model, record, threshold, perturbed)
                sensitivity = (changed - base) / DELTA_C if np.isfinite(changed) else np.nan
                day = pd.Timestamp(record["dates"][index])
                raw.append({"station":record["station"], "year":record["year"],
                            "stage":stage, "month":day.month, "day":day.day,
                            "sensitivity_days_per_c":sensitivity,
                            "model_start":model["start"], "response_law":"Q10 exponential"})

    daily = pd.DataFrame(raw)
    keys = ["station", "year", "month", "day"]
    wide = daily.pivot(index=keys, columns="stage", values="sensitivity_days_per_c").reset_index()
    wide["Duration"] = wide.get("Full bloom", np.nan) - wide.get("First bloom", np.nan)
    long = wide.melt(id_vars=["station", "year", "month", "day"],
                     value_vars=["First bloom", "Full bloom", "Duration"],
                     var_name="outcome", value_name="sensitivity_days_per_c")
    summary = (long.groupby(["station", "outcome", "month", "day"], as_index=False)
               .agg(sensitivity_days_per_c=("sensitivity_days_per_c", "mean"),
                    n_years=("year", "nunique")))
    summary["test_period"] = f"{TEST_START}-{TEST_END}"
    summary["response_law"] = "Q10 exponential"
    summary.to_csv(OUT, index=False)
    print(f"Kernel station/outcome groups: {summary.groupby(['station','outcome']).ngroups}")
    print(f"Mean absolute duration sensitivity: {summary[summary.outcome.eq('Duration')]['sensitivity_days_per_c'].abs().mean():.4f} days/C")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
