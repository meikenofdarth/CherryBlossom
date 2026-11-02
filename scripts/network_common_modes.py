"""Estimate common station bloom modes and screen red-noise residuals.

Uses the complete 1961--2010 station intersection for both bloom stages,
removes station-specific linear trends, and performs correlation-PCA. Period
and hinge scans are calibrated by AR(1) simulations with scan selection
repeated in every replicate. This is exploratory network-level evidence.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from scipy.optimize import minimize_scalar
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; PLOTS=ROOT/'plots'
INPUT=DATA/'station_year_phenology.csv'
WEATHER=DATA/'station_year_weather_jma.csv'
SUMMARY=DATA/'network_common_mode_summary.csv'
SCORES=DATA/'network_common_mode_scores.csv'
LOADINGS=DATA/'network_common_mode_loadings.csv'
BOOT=DATA/'network_common_mode_bootstrap.csv'
FIG=PLOTS/'network_common_modes.png'
START,END=1961,2010
N_SIM=1999; N_BOOT=1000; SEED=20261009; N_FREQ=300

def pca_matrix(years, matrix):
    # matrix is years x stations; remove each station's linear trend, then use correlation PCA.
    t=(years-years.mean())/max(years.std(),1.)
    X=np.column_stack([np.ones(len(t)),t])
    residual=matrix-X@np.linalg.lstsq(X,matrix,rcond=None)[0]
    sd=residual.std(axis=0,ddof=1); sd=np.where(sd>1e-9,sd,1.)
    Z=residual/sd
    vals,vecs=np.linalg.eigh((Z.T@Z)/(len(years)-1)); order=np.argsort(vals)[::-1]
    vals=vals[order]; vecs=vecs[:,order]
    scores=Z@vecs
    mean=Z.mean(axis=1)
    if np.corrcoef(scores[:,0],mean)[0,1]<0: scores[:,0]*=-1; vecs[:,0]*=-1
    return residual,Z,scores,vals/vals.sum(),vecs

def base_design(years):
    z=(years-years.mean())/max(years.std(),1.)
    return np.column_stack([np.ones(len(years)),z])

def fit_ar1(resid):
    r=resid-resid.mean()
    fit=minimize_scalar(lambda phi:float(np.sum((r[1:]-phi*r[:-1])**2)),bounds=(-.95,.95),method='bounded')
    return float(fit.x),max(float(r.std(ddof=1)),1e-8)

def sim_ar1(n,phi,sd,rng):
    x=np.empty(n); x[0]=rng.normal(0,sd)
    for i in range(1,n): x[i]=phi*x[i-1]+rng.normal(0,sd*np.sqrt(max(1-phi*phi,1e-8)))
    return x

def scan_period(y,years):
    base=base_design(years); beta=np.linalg.lstsq(base,y,rcond=None)[0]; resid=y-base@beta
    span=years.max()-years.min(); max_period=min(24.,span/3.)
    periods=np.linspace(3.,max_period,N_FREQ); q=[]
    for period in periods:
      phase=2*np.pi*(years-years.mean())/period
      waves=np.column_stack([np.sin(phase),np.cos(phase)])
      w=waves-base@np.linalg.lstsq(base,waves,rcond=None)[0]
      qmat,_=np.linalg.qr(w,mode='reduced'); q.append(qmat)
    q=np.stack(q)
    def stat(r):
      r=r-r.mean(); ss=float(r@r)
      return np.max(np.sum(np.einsum('fnp,n->fp',q,r)**2,axis=1)/max(ss,1e-12))
    powers=np.sum(np.einsum('fnp,n->fp',q,resid-resid.mean())**2,axis=1)/max(float((resid-resid.mean())@(resid-resid.mean())),1e-12)
    observed=float(powers.max()); phi,sd=fit_ar1(resid)
    return observed,float(periods[int(np.argmax(powers))]),phi,sd,base,q,stat

def scan_break(y,years):
    base=base_design(years); beta=np.linalg.lstsq(base,y,rcond=None)[0]; resid=y-base@beta
    candidates=years[10:-10]; q_hinges=[]
    for br in candidates:
      h=np.maximum(years-br,0)/10
      x=np.column_stack([base,h]); residualized=x[:,-1]-base@np.linalg.lstsq(base,x[:,-1],rcond=None)[0]
      qh,_=np.linalg.qr(residualized[:,None],mode='reduced'); q_hinges.append(qh[:,0])
    def stat(v):
      r=v-base@np.linalg.lstsq(base,v,rcond=None)[0]; ss=float(r@r)
      return float(np.max(np.array([qh@r for qh in q_hinges])**2)/max(ss,1e-12))
    values=np.array([float((qh@resid)**2)/max(float(resid@resid),1e-12) for qh in q_hinges])
    i=int(np.argmax(values)); return float(values[i]),float(candidates[i]),fit_ar1(resid),base,q_hinges,stat

def main():
    df=pd.read_csv(INPUT); df=df.loc[df.Year.between(START,END)&df.Main_Analysis_Eligible.fillna(False)]
    stages={'First bloom':'First_DOY','Full bloom':'Full_DOY'}
    tables={}
    for stage,col in stages.items():
      wide=df.pivot(index='Year',columns='Site Name',values=col).reindex(range(START,END+1))
      tables[stage]=wide
    common=set(tables['First bloom'].columns)&set(tables['Full bloom'].columns)
    common={s for s in common if tables['First bloom'][s].notna().all() and tables['Full bloom'][s].notna().all()}
    stations=sorted(common)
    if len(stations)<20: raise ValueError(f'Only {len(stations)} stations have complete two-stage coverage')
    years=np.arange(START,END+1); rng=np.random.default_rng(SEED)
    weather=pd.read_csv(WEATHER); temp=weather.dropna(subset=['Feb_Mar_Temp']).groupby('Year').Feb_Mar_Temp.mean()
    rows=[]; score_rows=[]; loading_rows=[]; boot_rows=[]; fig,axes=plt.subplots(2,1,figsize=(12,8),sharex=True,constrained_layout=True)
    geo=df[['Site Name','Latitude','Longitude']].dropna().drop_duplicates('Site Name').set_index('Site Name').reindex(stations)
    lat=geo.Latitude.to_numpy(float); lon=geo.Longitude.to_numpy(float)
    # approximate great-circle distances (km)
    rad=np.pi/180; distances=6371*np.arccos(np.clip(np.sin(lat[:,None]*rad)*np.sin(lat[None,:]*rad)+np.cos(lat[:,None]*rad)*np.cos(lat[None,:]*rad)*np.cos((lon[:,None]-lon[None,:])*rad),-1,1))
    for ax,(stage,col) in zip(axes,stages.items()):
      raw=tables[stage][stations].to_numpy(float)
      residual,Z,scores,props,loadings=pca_matrix(years,raw)
      corr=np.corrcoef(Z,rowvar=False); tri=np.triu_indices(len(stations),1)
      rho_dist=float(spearmanr(distances[tri],corr[tri]).statistic)
      # PC1 score and aggregate observed JMA temperature anomalies, detrended on common years.
      pc=scores[:,0]; common_years=np.intersect1d(years,temp.index.to_numpy(int)); ids=common_years-START
      tx=temp.loc[common_years].to_numpy(float); tt=base_design(common_years)
      pc_r=pc[ids]-tt@np.linalg.lstsq(tt,pc[ids],rcond=None)[0]
      tx_r=tx-tt@np.linalg.lstsq(tt,tx,rcond=None)[0]
      temp_r=float(np.corrcoef(pc_r,tx_r)[0,1]) if len(ids)>5 else np.nan
      # AR(1)-calibrated maximum period and hinge scans.
      obsp,bestp,phi,sd,base,q,period_stat=scan_period(pc,years)
      exceed=0
      for _ in range(N_SIM):
        noise=sim_ar1(len(years),phi,sd,rng); sr=noise-base@np.linalg.lstsq(base,noise,rcond=None)[0]
        exceed += period_stat(sr)>=obsp
      pper=(exceed+1)/(N_SIM+1)
      obsb,breakyear,(phi_b,sd_b),base_b,hinges,break_stat=scan_break(pc,years)
      exceed=0
      for _ in range(N_SIM):
        noise=sim_ar1(len(years),phi_b,sd_b,rng); sr=noise-base_b@np.linalg.lstsq(base_b,noise,rcond=None)[0]
        exceed += break_stat(sr)>=obsb
      pbreak=(exceed+1)/(N_SIM+1)
      rows.append(dict(stage=stage,n_stations=len(stations),n_years=len(years),pc1_variance_share=props[0],
        median_pairwise_detrended_corr=float(np.median(corr[tri])),distance_correlation_spearman=rho_dist,
        pc1_temp_anomaly_r=temp_r,n_temperature_years=len(ids),ar1_phi_period=phi,
        best_period_years=bestp,max_period_partial_variance=obsp,period_scan_p=pper,
        best_hinge_year=breakyear,hinge_max_partial_r2=obsb,hinge_scan_p=pbreak))
      score_rows.extend(dict(stage=stage,year=int(y),pc1_score=float(v),network_mean_standardized_anomaly=float(m))
                        for y,v,m in zip(years,pc,Z.mean(axis=1)))
      loading_rows.extend(dict(stage=stage,station=s,latitude=geo.loc[s,'Latitude'],longitude=geo.loc[s,'Longitude'],
                        pc1_loading=float(v)) for s,v in zip(stations,loadings[:,0]))
      # Five-year circular moving-block resampling of synchronous station vectors.
      bprops=[]; n=len(years)
      for b in range(N_BOOT):
        ix=[]
        while len(ix)<n:
          start=int(rng.integers(n)); ix.extend((start+np.arange(5))%n)
        zb=Z[np.asarray(ix[:n])]; zb=zb-zb.mean(axis=0); sdb=zb.std(axis=0,ddof=1); sdb=np.where(sdb>1e-9,sdb,1)
        ev=np.linalg.eigvalsh((zb/sdb).T@(zb/sdb)/(n-1)); bprops.append(float(ev[-1]/ev.sum()))
      boot_rows.append(dict(stage=stage,pc1_share_q025=np.quantile(bprops,.025),pc1_share_median=np.median(bprops),
                            pc1_share_q975=np.quantile(bprops,.975),bootstrap_draws=N_BOOT))
      ax.plot(years,pc,label='PC1: common bloom anomaly',color='#245c8a')
      ax.axhline(0,color='0.5',lw=.8); ax.set_ylabel(f'{stage}\nPC1 score'); ax.grid(alpha=.2)
    out=pd.DataFrame(rows)
    # Holm across the two stage tests, separately for periodicity and hinges.
    def holm(p):
      p=np.asarray(p,float); order=np.argsort(p); outp=np.empty_like(p); run=0
      for rank,i in enumerate(order): run=max(run,min(1.,(len(p)-rank)*p[i])); outp[i]=run
      return outp
    out['holm_period_p']=holm(out.period_scan_p); out['holm_hinge_p']=holm(out.hinge_scan_p)
    out.to_csv(SUMMARY,index=False); pd.DataFrame(score_rows).to_csv(SCORES,index=False)
    pd.DataFrame(loading_rows).to_csv(LOADINGS,index=False); pd.DataFrame(boot_rows).to_csv(BOOT,index=False)
    fig.supxlabel('Year'); fig.suptitle(f'Common detrended bloom modes, {len(stations)} complete stations ({START}–{END})')
    fig.savefig(FIG,dpi=180); plt.close(fig)
    print(out.round(3).to_string(index=False)); print(pd.DataFrame(boot_rows).round(3).to_string(index=False))
    print(f'Wrote {SUMMARY.relative_to(ROOT)}, {SCORES.relative_to(ROOT)}, {LOADINGS.relative_to(ROOT)}, {BOOT.relative_to(ROOT)}, {FIG.relative_to(ROOT)}')

if __name__=='__main__': main()
