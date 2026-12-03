"""Assess shared-Q10 duration kernel stability across chronological cutoffs."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from fit_daily_thermal_response import fit_law, records_by_stage
from fit_shared_two_threshold_model import tag,stage_thresholds
from thermal_sensitivity_kernels import crossing_offset

FOLDS=[(1980,1981,1994),(1990,1991,2005),(2005,2006,2024)]
OUT=ROOT/"data/shared_kernel_stability.csv"
DAILY_OUT=ROOT/"data/shared_kernel_stability_daily.csv"
DELTA=.1

def main():
    stages=records_by_stage(); records=stages["First bloom"]+stages["Full bloom"]
    summaries=[]; kernel_rows=[]
    for cutoff,lo,hi in FOLDS:
        train=[r for r in records if r["year"]<=cutoff]
        model=fit_law(tag(train))["q10_exponential"]
        site_f,_=stage_thresholds(model,train)
        raw={}
        for r in records:
            if not lo<=r["year"]<=hi:
                continue
            f=site_f.get(r["station"],{}).get(r["stage"])
            if f is None: continue
            base_temp=r["temps"]
            base,begin=crossing_offset(model,r,f,base_temp)
            if not np.isfinite(base): continue
            values={}
            for i in range(begin,len(base_temp)):
                altered=base_temp.copy(); altered[i]+=DELTA
                changed,_=crossing_offset(model,r,f,altered)
                sens=(changed-base)/DELTA if np.isfinite(changed) else np.nan
                d=pd.Timestamp(r["dates"][i])
                values[(d.month,d.day)]=sens
                kernel_rows.append({"station":r["station"],"year":r["year"],"stage":r["stage"],
                                    "month":d.month,"day":d.day,"sensitivity_days_per_c":sens,
                                    "training_end":cutoff,"test_start":lo,"test_end":hi})
            raw[(r["station"],r["year"],r["stage"])]=values
        stations=sorted({k[0] for k in raw})
        site_abs=[]
        for station in stations:
            dur=[]
            years=sorted({k[1] for k in raw if k[0]==station})
            for year in years:
                f=raw.get((station,year,"First bloom"),{})
                full=raw.get((station,year,"Full bloom"),{})
                for key in f.keys()&full.keys():
                    dur.append(full[key]-f[key])
            if dur:
                site_abs.append(float(np.nanmean(np.abs(dur))))
        a=np.array(site_abs,float)
        rng=np.random.default_rng(7100+cutoff)
        boot=np.array([np.mean(rng.choice(a,size=len(a),replace=True)) for _ in range(4000)]) if len(a) else np.array([])
        summaries.append({"training_end":cutoff,"test_start":lo,"test_end":hi,
                          "n_stations":len(a),"mean_station_mean_abs_duration_sensitivity":float(a.mean()) if len(a) else np.nan,
                          "station_bootstrap_ci_low":float(np.quantile(boot,.025)) if len(boot) else np.nan,
                          "station_bootstrap_ci_high":float(np.quantile(boot,.975)) if len(boot) else np.nan,
                          "beta":model["beta"],"selected_start":model["start"]})
    pd.DataFrame(summaries).to_csv(OUT,index=False)
    kernels=pd.DataFrame(kernel_rows)
    kernels.to_csv(DAILY_OUT,index=False)
    print(pd.DataFrame(summaries).to_string(index=False))
    print(f"Wrote {OUT.relative_to(ROOT)} and {DAILY_OUT.relative_to(ROOT)}")

if __name__=="__main__": main()
