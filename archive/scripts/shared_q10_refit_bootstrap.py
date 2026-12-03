"""Refit shared Q10 law under calendar-block resampling of training years."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from fit_daily_thermal_response import (records_by_stage,event_matrix,objective_from_accum,rate_values,predict,STARTS)
from fit_shared_two_threshold_model import tag

OUT=ROOT/"data/shared_q10_refit_bootstrap.csv"
N_BOOT=200;BLOCK=5
BETA_GRID=[.025,.05,.075,.10,.15,.20,.25,.30]

def main():
    by=records_by_stage();records=by["First bloom"]+by["Full bloom"]
    original=[r for r in records if 1954<=r["year"]<=1990]
    tagged=tag(original);years=np.arange(1954,1991)
    mats={s:event_matrix(tagged,s) for s in STARTS}
    indices_by_year={y:np.array([i for i,r in enumerate(tagged) if r["year"]==y],int) for y in years}
    test=[r for r in records if 1991<=r["year"]<=2005]
    rng=np.random.default_rng(74019);rows=[]
    for rep in range(N_BOOT):
        draw=[]
        while len(draw)<len(years):
            st=int(rng.integers(years.min(),years.max()-BLOCK+2));draw.extend(range(st,st+BLOCK))
        ix=np.concatenate([indices_by_year[y] for y in draw[:len(years)] if len(indices_by_year[y])])
        fit=None
        for start in STARTS:
            matrix=mats[start][ix]
            sample=[tagged[i] for i in ix]
            for beta in BETA_GRID:
                rates=np.exp(np.clip(beta*(np.array([-20,-10,-5,0,5,10,15,20,25,30])-10),-40,40))
                loss=objective_from_accum(matrix@rates,sample)
                if fit is None or loss<fit["objective"]:
                    fit={"kind":"q10_exponential","start":start,"beta":beta,"objective":loss}
        # Derive station-by-stage thresholds from the bootstrap's repeated events.
        matrix=mats[fit["start"]][ix];sample=[tagged[i] for i in ix]
        accum=matrix@np.exp(np.clip(fit["beta"]*(np.array([-20,-10,-5,0,5,10,15,20,25,30])-10),-40,40))
        grouped={}
        for r,a in zip(sample,accum):grouped.setdefault(r["station"],[]).append(float(a))
        fs={k:float(np.mean(v)) for k,v in grouped.items()}
        sites=sorted({r["station"] for r in original})
        n_ordered=0
        for site in sites:
            a=fs.get(f"{site}::First bloom");b=fs.get(f"{site}::Full bloom")
            if a is not None and b is not None:
                if b<=a: b=a+1e-8
                fs[f"{site}::Full bloom"]=b;n_ordered+=1
        errors={s:[] for s in ["First bloom","Full bloom"]}; dur_err=[]
        for r in test:
            threshold=fs.get(f"{r['station']}::{r['stage']}")
            if threshold is not None:
                errors[r["stage"]].append(predict(fit,r,threshold)-r["actual_doy"])
        # Paired duration errors use only station-years with both stages.
        predmap={}
        for r in test:
            threshold=fs.get(f"{r['station']}::{r['stage']}")
            if threshold is not None:predmap[(r["station"],r["year"],r["stage"])]=predict(fit,r,threshold)
        actualmap={(r["station"],r["year"],r["stage"]):r["actual_doy"] for r in test}
        pairs=set((s,y) for s,y,st in predmap)
        for s,y in pairs:
            if all((s,y,st) in predmap and (s,y,st) in actualmap for st in ["First bloom","Full bloom"]):
                pdur=predmap[(s,y,"Full bloom")]-predmap[(s,y,"First bloom")]
                adur=actualmap[(s,y,"Full bloom")]-actualmap[(s,y,"First bloom")]
                dur_err.append(pdur-adur)
        for stage,e in errors.items():
            rows.append({"replicate":rep,"response_law":"Q10 exponential","stage":stage,
                         "start":fit["start"],"beta":fit["beta"],"training_objective":fit["objective"],
                         "ordered_station_threshold_pairs":n_ordered,
                         "test_rmse_days":float(np.sqrt(np.mean(np.asarray(e)**2))) if e else np.nan,
                         "test_mae_days":float(np.mean(np.abs(e))) if e else np.nan,
                         "duration_rmse_days":float(np.sqrt(np.mean(np.asarray(dur_err)**2))) if dur_err else np.nan})
    out=pd.DataFrame(rows);out.to_csv(OUT,index=False)
    summary=(out.groupby("stage").agg(median_rmse=("test_rmse_days","median"),
             rmse_ci_low=("test_rmse_days",lambda s:s.quantile(.025)),rmse_ci_high=("test_rmse_days",lambda s:s.quantile(.975)),
             start_mode=("start",lambda s:s.mode().iloc[0]),beta_median=("beta","median"),
             beta_ci_low=("beta",lambda s:s.quantile(.025)),beta_ci_high=("beta",lambda s:s.quantile(.975)),
             duration_rmse_median=("duration_rmse_days","median")).reset_index())
    print(summary.to_string(index=False));print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__":main()
