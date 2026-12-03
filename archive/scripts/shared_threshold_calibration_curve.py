"""LOSO learning curve for local first/full thresholds under shared Q10 R(T)."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from fit_daily_thermal_response import fit_law,records_by_stage,rate_values,start_index,predict
from fit_shared_two_threshold_model import tag,stage_thresholds
from validate_daily_thermal_baseline import fit_predict

OUT=ROOT/"data/shared_threshold_calibration_curve.csv"
CAL=[0,1,2,5,10,20]
TRAIN_END=2005
TEST_START=2006

def local_f(model,rows):
    vals=[]
    for r in rows:
        begin=start_index(r,model["start"])
        vals.append(float(np.sum(rate_values(model,r["temps"][begin:r["event_index"]+1]))))
    return float(np.mean(vals)) if vals else np.nan

def main():
    by=records_by_stage(); allr=by["First bloom"]+by["Full bloom"]
    rows=[]
    for held in sorted({r["station"] for r in allr}):
        pooled=[r for r in allr if r["station"]!=held and r["year"]<=TRAIN_END]
        local={stage:sorted([r for r in by[stage] if r["station"]==held],key=lambda x:x["year"]) for stage in by}
        if len(pooled)<200 or any(len(v)<30 for v in local.values()): continue
        model=fit_law(tag(pooled))["q10_exponential"]
        pooled_pair=stage_thresholds(model,pooled)[1]
        # A stage-specific pooled Feb--March comparator, fit without the held-out site.
        baseline_preds={}
        tests={stage:[r for r in local[stage] if r["year"]>=TEST_START] for stage in by}
        for stage in by:
            train_stage=[r for r in by[stage] if r["station"]!=held and r["year"]<=TRAIN_END]
            baseline_preds[stage]=fit_predict(train_stage,tests[stage],True)[0]
        for n in CAL:
            stage_f={}
            for stage in by:
                cal=[r for r in local[stage] if r["year"]<=TRAIN_END][:n]
                stage_f[stage]=pooled_pair[stage] if n==0 else local_f(model,cal)
            # Keep biologically ordered thresholds after sparse local calibration.
            if stage_f["Full bloom"]<=stage_f["First bloom"]:
                stage_f["Full bloom"]=stage_f["First bloom"]+1e-8
            errs={stage:[] for stage in by}; base_err={stage:[] for stage in by}
            for stage in by:
                for r,pbase in zip(tests[stage],baseline_preds[stage]):
                    pred=predict(model,r,stage_f[stage])
                    errs[stage].append(pred-r["actual_doy"])
                    base_err[stage].append(pbase-r["actual_doy"])
            for stage in by:
                e=np.asarray(errs[stage]); be=np.asarray(base_err[stage])
                rows.append({"heldout_station":held,"bloom_stage":stage,"calibration_years":n,
                             "response_law":"Shared Q10 exponential","training_end":TRAIN_END,
                             "test_start":TEST_START,"n_test":len(e),
                             "test_rmse_days":float(np.sqrt(np.mean(e**2))),
                             "test_mae_days":float(np.mean(np.abs(e))),"test_bias_days":float(np.mean(e)),
                             "baseline_rmse_days":float(np.sqrt(np.mean(be**2))),
                             "estimated_F_star":stage_f[stage],"shared_start":model["start"],
                             "shared_beta":model["beta"],"ordered_thresholds":True})
    out=pd.DataFrame(rows); out.to_csv(OUT,index=False)
    summary=(out.groupby(["bloom_stage","calibration_years"],as_index=False)
             .agg(median_rmse=("test_rmse_days","median"),median_baseline_rmse=("baseline_rmse_days","median"),
                  median_mae=("test_mae_days","median"),n_stations=("heldout_station","nunique")))
    print(summary.to_string(index=False)); print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__": main()
