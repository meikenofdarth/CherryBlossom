"""Compare shared two-threshold duration predictions against window-specific slopes."""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "data/shared_two_threshold_predictions.csv"
PANEL = ROOT / "data/station_seasonal_window_panel.csv"
OUT = ROOT / "data/shared_duration_window_mechanism.csv"
MODELS = ["Q10 exponential", "Sigmoid response", "Learned monotone spline"]


def slope(x, y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    if len(x)<8 or np.ptp(x)==0:
        return np.nan
    return float(np.polyfit(x,y,1)[0])


def main():
    pred=pd.read_csv(PRED)
    pred=pred[pred.validation.eq("chronological")&pred.model.isin(MODELS)
              &pred.year.between(1991,2024)]
    pred=pred.drop_duplicates(["station","year","bloom_stage","model"])
    pred_w=pred.pivot(index=["station","year","model"],columns="bloom_stage",values="predicted_doy").reset_index()
    actual_rows=pred.drop_duplicates(["station","year","bloom_stage"])
    act=actual_rows.pivot(index=["station","year"],columns="bloom_stage",values="actual_doy").reset_index()
    pred_w=pred_w.merge(act[["station","year","First bloom","Full bloom"]].rename(
        columns={"First bloom":"actual_first_doy","Full bloom":"actual_full_doy"}),
        on=["station","year"],how="left",validate="many_to_one")
    pred_w["predicted_duration"]=pred_w["Full bloom"]-pred_w["First bloom"]
    pred_w["observed_duration"]=pred_w["actual_full_doy"]-pred_w["actual_first_doy"]
    panel=pd.read_csv(PANEL)
    merged=pred_w.merge(panel,on=["station","year"],how="inner",validate="many_to_many")
    rows=[]
    for (model,window),g in merged.groupby(["model","window"]):
        obs_slopes=[]; fit_slopes=[]; rmse=[]; station_n=0
        for _,sg in g.groupby("station"):
            if len(sg)<8:
                continue
            a=slope(sg.temperature_c,sg.observed_duration)
            b=slope(sg.temperature_c,sg.predicted_duration)
            if np.isfinite(a) and np.isfinite(b):
                obs_slopes.append(a); fit_slopes.append(b); station_n+=1
                rmse.extend((sg.predicted_duration-sg.observed_duration).to_numpy(float)**2)
        signs=int(sum(np.sign(a)==np.sign(b) for a,b in zip(obs_slopes,fit_slopes)))
        rho=float(spearmanr(obs_slopes,fit_slopes).statistic) if station_n>=3 else np.nan
        rows.append({"model":model,"window":window,"n_stations":station_n,
                     "slope_signs_reproduced":signs,"slope_sign_fraction":signs/station_n if station_n else np.nan,
                     "station_slope_spearman":rho,"median_observed_station_slope":float(np.median(obs_slopes)) if obs_slopes else np.nan,
                     "median_predicted_station_slope":float(np.median(fit_slopes)) if fit_slopes else np.nan,
                     "pooled_duration_rmse_days":float(np.sqrt(np.mean(rmse))) if rmse else np.nan,
                     "n_station_years":len(g)})
    out=pd.DataFrame(rows)
    out.to_csv(OUT,index=False)
    print(out.to_string(index=False))
    print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__":
    main()
