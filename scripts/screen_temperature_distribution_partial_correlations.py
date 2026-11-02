"""Exploratory station/year-FE partial correlations for distribution features."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
IN=ROOT/"data/temp_distribution_features.csv"
OUT=ROOT/"data/temp_distribution_partial_correlations.csv"
FEATURES=[
    "pre_bloom_T_std","pre_bloom_T_iqr","pre_bloom_n_below_0","pre_bloom_n_below_m5",
    "pre_bloom_n_above_10","pre_bloom_n_above_15","pre_bloom_max_warm_spell",
    "pre_bloom_max_cold_spell","pre_bloom_max_frost_spell","pre_bloom_dT_mean",
    "pre_bloom_dT_max","pre_bloom_DTR_mean","pre_bloom_n_frost_min",
    "pre_bloom_humidity_mean","pre_bloom_pressure_mean","pre_bloom_sunshine_mean",
]

def residualize(y,x):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    return y-x@b

def main():
    d=pd.read_csv(IN)
    d=d[d["Main_Analysis_Eligible"].fillna(False).astype(bool)].copy()
    rows=[]
    for outcome in ["First_DOY","Full_DOY"]:
        for feat in FEATURES:
            if feat not in d:continue
            cols=[outcome,"pre_bloom_T_mean",feat,"Site Name","Season_Year"]
            q=d[cols].dropna()
            if len(q)<100 or q["Site Name"].nunique()<5:continue
            # Remove station and calendar-year mean shifts plus average temperature.
            station=pd.get_dummies(q["Site Name"],drop_first=True,dtype=float).to_numpy()
            year=pd.get_dummies(q["Season_Year"],drop_first=True,dtype=float).to_numpy()
            mean=q["pre_bloom_T_mean"].to_numpy(float)
            controls=np.column_stack([np.ones(len(q)),station,year,mean])
            yr=residualize(q[outcome].to_numpy(float),controls)
            xr=residualize(q[feat].to_numpy(float),controls)
            denom=np.sqrt(np.sum(yr**2)*np.sum(xr**2))
            pr=float(np.sum(yr*xr)/denom) if denom>0 else np.nan
            # Partial slope is in bloom days per feature unit.
            coef=float(np.sum(yr*xr)/np.sum(xr**2)) if np.sum(xr**2)>0 else np.nan
            rows.append({"outcome":outcome,"feature":feat,"n_station_years":len(q),
                         "n_stations":q["Site Name"].nunique(),"partial_r":pr,
                         "partial_slope_days_per_unit":coef,
                         "feature_stations":q["Site Name"].nunique(),
                         "controls":"station FE + year FE + pre-bloom mean temperature"})
    out=pd.DataFrame(rows).sort_values(["outcome","partial_r"],key=lambda s:s.abs() if s.name=="partial_r" else s,ascending=[True,False])
    out.to_csv(OUT,index=False)
    print(out.groupby("outcome",group_keys=False).head(10).to_string(index=False))
    print(f"\nWrote {OUT.relative_to(ROOT)}")

if __name__=="__main__":main()
