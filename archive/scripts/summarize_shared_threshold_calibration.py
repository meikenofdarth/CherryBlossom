"""Paired station-bootstrap intervals for shared-threshold learning curves."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"data/shared_threshold_calibration_curve.csv"
OUT=ROOT/"data/shared_threshold_calibration_summary.csv"

def main():
    d=pd.read_csv(SRC); rng=np.random.default_rng(603)
    rows=[]
    for (stage,n),g in d.groupby(["bloom_stage","calibration_years"]):
        g=g.drop_duplicates("heldout_station")
        delta=(g.test_rmse_days-g.baseline_rmse_days).to_numpy(float)
        boot=np.median(delta[rng.integers(0,len(delta),size=(10000,len(delta)))],axis=1)
        rows.append({"bloom_stage":stage,"calibration_years":n,"n_stations":len(g),
                     "median_shared_rmse":np.median(g.test_rmse_days),
                     "median_baseline_rmse":np.median(g.baseline_rmse_days),
                     "median_paired_rmse_difference":np.median(delta),
                     "paired_station_bootstrap_ci_low":np.quantile(boot,.025),
                     "paired_station_bootstrap_ci_high":np.quantile(boot,.975)})
    out=pd.DataFrame(rows); out.to_csv(OUT,index=False)
    print(out.to_string(index=False)); print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__":main()
