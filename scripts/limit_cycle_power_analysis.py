"""Estimate nominal power to detect injected sinusoidal bloom cycles.

Uses the same s=25*n spline phase-path closure statistic as the surrogate
calibration and each series' observed-year mask. Detection is nominal 5% per
station-stage (not familywise across stations); results are sensitivity bounds.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import UnivariateSpline

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'data/station_year_weather_jma.csv'
NULLS=ROOT/'data/surrogate_loop_calibration.csv'
OUT=ROOT/'data/limit_cycle_power.csv'
SEED=20261006
N_ALT=100
PERIODS=[5.,10.,20.]
AMPLITUDES=[1.,2.,4.,6.]

def design(year,temp):
    return np.column_stack([np.ones(len(year)),(year-year.mean())/max(year.std(),1),
       (temp-temp.mean())/max(temp.std(),1e-8)])
def closure(year,y):
    grid=np.linspace(year.min(),year.max(),600)
    sp=UnivariateSpline(year,y,s=25*len(y)); x=sp(grid); dx=sp.derivative()(grid)
    sx=max(float(np.ptp(y)),1.); sd=max(float(np.ptp(np.gradient(y,year))),.1)
    p=np.column_stack([x/sx,dx/sd]); length=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    return float(np.linalg.norm(p[-1]-p[0])/max(length,1e-12))
def ar1(year,resid,rng):
    z=resid-resid.mean(); phi=np.clip(np.sum(z[:-1]*z[1:])/max(np.sum(z[:-1]**2),1e-12),-.95,.95)
    sd=max(float(z.std(ddof=1)),1e-6); out=np.empty(len(year)); out[0]=rng.normal(0,sd)
    for i,g in enumerate(np.diff(year).astype(int),1):
        a=phi**g; out[i]=a*out[i-1]+rng.normal(0,sd*np.sqrt(max(1-a*a,1e-8)))
    return out

def main():
    rng=np.random.default_rng(SEED); d=pd.read_csv(INPUT); d=d.loc[d.Main_Analysis_Eligible.fillna(False)]
    cal=pd.read_csv(NULLS)
    records=[]
    for station,g in d.groupby('Site Name',sort=True):
      for stage,col in [('First bloom','First_DOY'),('Full bloom','Full_DOY')]:
        q=g[['Year',col,'Feb_Mar_Temp']].dropna().sort_values('Year')
        if len(q)<40: continue
        year=q.Year.to_numpy(float); y=q[col].to_numpy(float); temp=q.Feb_Mar_Temp.to_numpy(float)
        X=design(year,temp); mu=X@np.linalg.lstsq(X,y,rcond=None)[0]; resid=y-mu
        sub=cal[(cal.station==station)&(cal.bloom_stage==stage)]
        # Conservative nominal cutoff: smallest 5th-percentile closure threshold
        # across the three tested null families.
        cutoff=float(sub.surrogate_q05_closure.min())
        for period in PERIODS:
          for amp in AMPLITUDES:
            hits=0
            for _ in range(N_ALT):
              noise=ar1(year,resid,rng)
              cyc=amp*np.sin(2*np.pi*(year-year.min())/period + rng.uniform(0,2*np.pi))
              hits += closure(year,mu+noise+cyc)<=cutoff
            records.append(dict(station=station,bloom_stage=stage,n=len(y),period_years=period,
              amplitude_days=amp,nominal_closure_cutoff=cutoff,detections=hits,simulations=N_ALT,
              detection_probability=hits/N_ALT))
    out=pd.DataFrame(records); out.to_csv(OUT,index=False)
    summary=out.groupby(['period_years','amplitude_days']).detection_probability.agg(['median','mean']).reset_index()
    summary.to_csv(ROOT/'data/limit_cycle_power_summary.csv',index=False)
    print(f'Wrote {OUT.relative_to(ROOT)} ({len(out)} series/cycle cases)')
    print('Median detection probability:')
    print(summary.pivot(index='period_years',columns='amplitude_days',values='median').round(2).to_string())
    print('Averaged over station-stage series:')
    print(summary.pivot(index='period_years',columns='amplitude_days',values='mean').round(2).to_string())

if __name__=='__main__': main()
