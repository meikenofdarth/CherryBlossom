"""Five-year calendar-block uncertainty for window slopes and shared Q10 check."""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]
PANEL=ROOT/"data/station_seasonal_window_panel.csv"
PRED=ROOT/"data/shared_two_threshold_predictions.csv"
OUT=ROOT/"data/window_mechanism_block_bootstrap.csv"
WINDOWS=["legacy_Feb_Mar","Nov_to_climatological_first","last_30d_before_climatological_first","climatological_first_to_full"]
N_BOOT=1000
BLOCK=5

def get_slope(x,y,years):
    x=np.asarray(x,float); y=np.asarray(y,float); years=np.asarray(years,float)
    ok=np.isfinite(x)&np.isfinite(y)&np.isfinite(years)
    if ok.sum()<8 or np.ptp(x[ok])==0: return np.nan
    yy=years[ok]-years[ok].mean()
    return float(np.linalg.lstsq(np.column_stack([np.ones(ok.sum()),x[ok],yy]),y[ok],rcond=None)[0][1])

def main():
    panel=pd.read_csv(PANEL)
    pred=pd.read_csv(PRED)
    pred=pred[pred.validation.eq("chronological")&pred.model.eq("Q10 exponential")&pred.year.between(1991,2024)]
    pred=pred.drop_duplicates(["station","year","bloom_stage"])
    wide=pred.pivot(index=["station","year"],columns="bloom_stage",values="predicted_doy").reset_index()
    actual=pred.drop_duplicates(["station","year","bloom_stage"]).pivot(index=["station","year"],columns="bloom_stage",values="actual_doy").reset_index()
    wide=wide.merge(actual[["station","year","First bloom","Full bloom"]].rename(columns={"First bloom":"actual_first","Full bloom":"actual_full"}),on=["station","year"])
    wide["pred_duration"]=wide["Full bloom"]-wide["First bloom"]
    wide["obs_duration"]=wide["actual_full"]-wide["actual_first"]
    merged=panel.merge(wide[["station","year","pred_duration","obs_duration"]],on=["station","year"],how="inner")
    years=np.arange(1991,2025)
    rng=np.random.default_rng(20261006)
    results=[]
    for wi,window in enumerate(WINDOWS):
        dat=merged[merged.window.eq(window)]
        by_year={int(y):g for y,g in dat.groupby("year")}
        samples=[]
        for b in range(N_BOOT):
            draw=[]
            while len(draw)<len(years):
                start=int(rng.integers(years.min(),years.max()-BLOCK+2))
                draw.extend(range(start,start+BLOCK))
            draw=draw[:len(years)]
            # Append each sampled calendar year as a distinct bootstrap position.
            pieces=[]
            for pos,y in enumerate(draw):
                if y not in by_year: continue
                part=by_year[y].copy(); part["boot_year"]=pos
                pieces.append(part)
            if not pieces: continue
            boot=pd.concat(pieces,ignore_index=True)
            obs_sl=[]; pred_sl=[]
            for _,g in boot.groupby("station"):
                a=get_slope(g.temperature_c,g.obs_duration,g.boot_year)
                p=get_slope(g.temperature_c,g.pred_duration,g.boot_year)
                if np.isfinite(a) and np.isfinite(p): obs_sl.append(a); pred_sl.append(p)
            if len(obs_sl)>=3:
                samples.append([np.median(obs_sl),np.median(pred_sl),
                                np.mean(np.sign(obs_sl)==np.sign(pred_sl)),
                                spearmanr(obs_sl,pred_sl).statistic])
        arr=np.asarray(samples,float)
        for metric,col in [("observed_median_slope",0),("predicted_median_slope",1),
                           ("station_sign_agreement",2),("station_slope_spearman",3)]:
            results.append({"window":window,"metric":metric,"estimate":float(np.nanmedian(arr[:,col])),
                            "block_bootstrap_ci_low":float(np.nanquantile(arr[:,col],.025)),
                            "block_bootstrap_ci_high":float(np.nanquantile(arr[:,col],.975)),
                            "n_bootstrap":len(arr),"block_years":BLOCK})
    out=pd.DataFrame(results); out.to_csv(OUT,index=False)
    print(out.to_string(index=False))
    print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__": main()
