"""Calibrate smoothed phase-path closure against climate/noise surrogates.

Uses the same cubic smoothing-spline budget (s=25*n) and 600-point phase
grid as the exploratory smoothing audit. Missing years remain missing: annual
surrogates are sampled back at each station's observed years.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import UnivariateSpline
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/station_year_weather_jma.csv"
OUT = ROOT / "data/surrogate_loop_calibration.csv"
N_SIM = 1000
SEED = 20261005
MIN_N = 40

def design(year, temp):
    year = np.asarray(year, float); temp = np.asarray(temp, float)
    return np.column_stack([np.ones(len(year)), (year-year.mean())/max(year.std(),1),
                            (temp-temp.mean())/max(temp.std(),1e-8)])

def loop_stat(year, y):
    grid = np.linspace(year.min(), year.max(), 600)
    spline = UnivariateSpline(year, y, s=25*len(y))
    x, dx = spline(grid), spline.derivative()(grid)
    sx, sd = max(float(np.ptp(y)),1.0), max(float(np.ptp(np.gradient(y,year))),.1)
    p = np.column_stack([x/sx,dx/sd])
    length = np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    closure = np.linalg.norm(p[-1]-p[0])/max(length,1e-12)
    area = .5*abs(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))
    return float(closure),float(area)

def ar1_sim(year, resid, rng):
    gaps=np.diff(year).astype(int); r=resid-resid.mean()
    if len(r)<3: return rng.normal(0,max(r.std(),1e-6),len(r))
    gaps=np.diff(year).astype(int)
    fit=minimize_scalar(lambda phi: float(np.sum((r[1:]-phi**gaps*r[:-1])**2)),
                        bounds=(-.95,.95),method='bounded')
    phi=float(fit.x)
    sd=max(float(r.std(ddof=1)),1e-6)
    z=np.empty(len(year)); z[0]=rng.normal(0,sd)
    for i,g in enumerate(gaps,1):
        a=phi**g; z[i]=a*z[i-1]+rng.normal(0,sd*np.sqrt(max(1-a*a,1e-8)))
    return z

def block_resid(year,resid,rng,block=5):
    full=np.full(int(year.max()-year.min()+1),np.nan); full[(year-year.min()).astype(int)]=resid
    # circular 5-year blocks from available residuals; sampled annual positions preserve gaps
    vals=resid-resid.mean(); out=[]
    while len(out)<len(full):
        start=int(rng.integers(len(vals)))
        out.extend(vals[(start+np.arange(block))%len(vals)])
    return np.asarray(out[:len(full)])[(year-year.min()).astype(int)]

def phase_resid(year,resid,rng):
    # Approximate annual phase randomization: interpolate only to construct a
    # regular annual sequence, randomize phases, then restore observed-year mask.
    annual=np.interp(np.arange(year.min(),year.max()+1),year,resid)
    f=np.fft.rfft(annual); phases=rng.uniform(0,2*np.pi,len(f))
    phases[0]=0
    if len(annual)%2==0: phases[-1]=0
    randomized=np.fft.irfft(np.abs(f)*np.exp(1j*phases),n=len(annual))
    return randomized[(year-year.min()).astype(int)]

def holm(p):
    p=np.asarray(p,float); order=np.argsort(p); out=np.empty_like(p); run=0
    for j,i in enumerate(order): run=max(run,min(1.,(len(p)-j)*p[i])); out[i]=run
    return out

def main():
    df=pd.read_csv(INPUT); df=df.loc[df.Main_Analysis_Eligible.fillna(False)]
    rng=np.random.default_rng(SEED); records=[]
    for station,g in df.groupby('Site Name',sort=True):
      for stage,col in [('First bloom','First_DOY'),('Full bloom','Full_DOY')]:
        d=g[['Year',col,'Feb_Mar_Temp']].dropna().sort_values('Year')
        if len(d)<MIN_N: continue
        year=d.Year.to_numpy(float); y=d[col].to_numpy(float); temp=d.Feb_Mar_Temp.to_numpy(float)
        X=design(year,temp); beta=np.linalg.lstsq(X,y,rcond=None)[0]; mu=X@beta; resid=y-mu
        observed=loop_stat(year,y); vals={k:[] for k in ['trend_temp_ar1','climate_block5','phase_randomized']}
        for _ in range(N_SIM):
          sur={'trend_temp_ar1':mu+ar1_sim(year,resid,rng),
               'climate_block5':mu+block_resid(year,resid,rng),
               'phase_randomized':mu+phase_resid(year,resid,rng)}
          for k,yy in sur.items(): vals[k].append(loop_stat(year,yy))
        for null,arr in vals.items():
          a=np.asarray(arr); p=(1+np.sum(a[:,0]<=observed[0]))/(N_SIM+1)
          records.append(dict(station=station,bloom_stage=stage,n=len(y),start_year=int(year.min()),end_year=int(year.max()),
             observed_closure_ratio=observed[0],observed_signed_path_area=observed[1],null_model=null,
             surrogate_median_closure=np.median(a[:,0]),surrogate_q05_closure=np.quantile(a[:,0],.05),
             closure_lower_tail_p=p,surrogate_median_area=np.median(a[:,1]),
             observed_area_upper_tail_p=(1+np.sum(a[:,1]>=observed[1]))/(N_SIM+1),simulations=N_SIM))
    out=pd.DataFrame(records)
    # Correct closure tests across all station-stage/null combinations.
    out['holm_closure_p']=holm(out.closure_lower_tail_p)
    out.to_csv(OUT,index=False)
    print(f'Wrote {OUT.relative_to(ROOT)} ({len(out)} station-stage/null rows)')
    print('Closure tests Holm-significant:',int((out.holm_closure_p<.05).sum()))
    print(out.groupby('null_model').agg(median_observed_closure=('observed_closure_ratio','median'),
      median_null_closure=('surrogate_median_closure','median'),minimum_p=('closure_lower_tail_p','min')).round(3).to_string())

if __name__=='__main__': main()
