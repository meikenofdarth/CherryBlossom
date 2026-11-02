"""Propagate training-climatology date uncertainty into seasonal duration slopes."""
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
PH=ROOT/"data/station_year_phenology.csv"
WX=ROOT/"data/jma_daily_nov_may_available.csv"
OUT=ROOT/"data/window_boundary_bootstrap.csv"
N_BOOT=500; BLOCK=5

def monthday_to_doy(value):
    if pd.isna(value): return np.nan
    return pd.Timestamp(f"2001-{pd.Timestamp(value).month:02d}-{pd.Timestamp(value).day:02d}").dayofyear

def doy_date(year,doy):
    d=date(2001,1,1)+pd.Timedelta(days=int(doy)-1)
    return date(year,d.month,d.day)

def main():
    ph=pd.read_csv(PH);ph["Year"]=pd.to_numeric(ph.Year,errors="coerce")
    ph=ph[ph.Year.notna()].copy();ph["Year"]=ph.Year.astype(int)
    ph["first_doy"]=ph.First_DT.map(monthday_to_doy);ph["full_doy"]=ph.Full_DT.map(monthday_to_doy)
    hist=ph[ph.Year.between(1954,1990)];test=ph[ph.Year.between(1991,2024)]
    wx=pd.read_csv(WX);wx["Date"]=pd.to_datetime(wx.Date,format="mixed",errors="coerce").dt.normalize();wx["Temp"]=pd.to_numeric(wx.Temp,errors="coerce")
    # Per-station ordinal-indexed prefix sums make every candidate window O(1).
    base=date(1990,11,1).toordinal();end=date(2025,6,1).toordinal();length=end-base
    prefixes={}
    for site,g in wx.dropna(subset=["Date"]).groupby("Site Name"):
        x=np.full(length,np.nan)
        for d,t in zip(g.Date,g.Temp):
            if pd.isna(t):continue
            ix=d.date().toordinal()-base
            if 0<=ix<length:x[ix]=float(t)
        ok=np.isfinite(x);prefixes[site]=(np.r_[0.,np.cumsum(np.where(ok,x,0.))],np.r_[0,np.cumsum(ok.astype(int))])
    histmap={(r["Site Name"],int(r.Year)):(r.first_doy,r.full_doy) for _,r in hist.iterrows()}
    testgroups={s:g for s,g in test.groupby("Site Name")}
    testyears=np.arange(1991,2025);trainyears=np.arange(1954,1991);rng=np.random.default_rng(199011)
    results=[]
    for rep in range(N_BOOT):
        draw=[]
        while len(draw)<len(trainyears):
            st=int(rng.integers(trainyears.min(),trainyears.max()-BLOCK+2));draw.extend(range(st,st+BLOCK))
        draw=draw[:len(trainyears)]
        for window in ["Nov_to_first","last30_before_first","first_to_full"]:
            site_slopes=[]
            for site,g in testgroups.items():
                if site not in prefixes:continue
                pairs=[histmap[(site,y)] for y in draw if (site,y) in histmap]
                if len(pairs)<15:continue
                fvals=np.asarray([p[0] for p in pairs],float);uvals=np.asarray([p[1] for p in pairs],float)
                fvals=fvals[np.isfinite(fvals)];uvals=uvals[np.isfinite(uvals)]
                if len(fvals)<15 or len(uvals)<15:continue
                first=float(np.median(fvals));full=float(np.median(uvals))
                if not np.isfinite(first+full):continue
                sums,counts=prefixes[site];xx=[];yy=[];yrs=[]
                for r in g.itertuples(index=False):
                    if pd.isna(r.Duration_Days):continue
                    year=int(r.Year)
                    if window=="Nov_to_first": a=date(year-1,11,1);z=doy_date(year,first)
                    elif window=="last30_before_first": z0=doy_date(year,first);a=date.fromordinal(z0.toordinal()-30);z=date.fromordinal(z0.toordinal()-1)
                    else:a=doy_date(year,first);z=doy_date(year,full)
                    ia=a.toordinal()-base;iz=z.toordinal()-base+1
                    n=iz-ia
                    if ia<0 or iz>length or n<=0:continue
                    count=int(counts[iz]-counts[ia])
                    if count/n<.95:continue
                    xx.append((sums[iz]-sums[ia])/count);yy.append(float(r.Duration_Days));yrs.append(year)
                if len(xx)<8 or np.ptp(xx)==0:continue
                yr=np.asarray(yrs,float);x=np.asarray(xx);y=np.asarray(yy)
                beta=np.linalg.lstsq(np.column_stack([np.ones(len(x)),x,yr-yr.mean()]),y,rcond=None)[0][1]
                site_slopes.append(float(beta))
            if site_slopes:
                results.append({"replicate":rep,"window":window,"median_station_slope":float(np.median(site_slopes)),"n_stations":len(site_slopes)})
    boot=pd.DataFrame(results);boot.to_csv(ROOT/"data/window_boundary_bootstrap_replicates.csv",index=False)
    summary=(boot.groupby("window").agg(median_slope=("median_station_slope","median"),
             ci_low=("median_station_slope",lambda s:s.quantile(.025)),ci_high=("median_station_slope",lambda s:s.quantile(.975)),
             median_stations=("n_stations","median")).reset_index())
    summary["bootstrap_replicates"]=N_BOOT;summary["boundary_method"]="5-year block resampling of 1954-1990 phenology years"
    summary.to_csv(OUT,index=False);print(summary.to_string(index=False));print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__=="__main__":main()
