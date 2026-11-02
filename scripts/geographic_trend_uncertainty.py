"""Spatially cautious meta-regression of common-window station trends.

Station trends are estimated over 1961--2010 with a row-order HAC covariance
(lag 3) as a sensitivity to within-station autocorrelation. Trend-vs-latitude
meta-regressions use inverse trend-variance weights and HC3 intervals; spatial
grid-block resampling and inverse-distance residual Moran diagnostics expose
remaining dependence and endpoint sensitivity.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; PLOTS=ROOT/'plots'
INPUT=DATA/'station_year_phenology.csv'
OUT=DATA/'geographic_trend_uncertainty.csv'
STATION_OUT=DATA/'geographic_station_trends_hac.csv'
BOOT_OUT=DATA/'geographic_spatial_block_bootstrap.csv'
FIG=ROOT/'plots'/'geographic_trend_bootstrap.png'
N_BOOT=2000; N_PERM=4999; SEED=20261010

def station_trends():
    d=pd.read_csv(INPUT)
    d=d.loc[d.Year.between(1961,2010)&d.Species_Assumption.fillna(False)&~d.Species_Change_Flag.fillna(False)].copy()
    rows=[]
    for station,g in d.groupby('Site Name'):
      g=g.sort_values('Year')
      row={'station':station,'latitude':float(g.Latitude.iloc[0]),'longitude':float(g.Longitude.iloc[0])}
      for col,name in [('Full_DOY','full_bloom'),('Duration_Days','duration')]:
        q=g[['Year',col]].dropna()
        if len(q)<40: continue
        X=sm.add_constant(q.Year.to_numpy(float)-1961)
        fit=sm.OLS(q[col].to_numpy(float),X).fit(cov_type='HAC',cov_kwds={'maxlags':3})
        row[f'{name}_trend_days_decade']=float(fit.params[1]*10)
        row[f'{name}_se_days_decade']=float(fit.bse[1]*10)
        row[f'{name}_n']=len(q)
      if 'full_bloom_trend_days_decade' in row and 'duration_trend_days_decade' in row: rows.append(row)
    return pd.DataFrame(rows)

def wls_fit(d,outcome):
    y=d[outcome].to_numpy(float); x=d.latitude.to_numpy(float)
    se=np.maximum(d[f'{outcome.replace("trend_days_decade","se_days_decade")}'].to_numpy(float),1e-6)
    X=sm.add_constant(x)
    fit=sm.WLS(y,X,weights=1/se**2).fit(cov_type='HC3')
    ci=np.asarray(fit.conf_int())
    return fit,dict(latitude_slope=float(fit.params[1]),latitude_ci_low=float(ci[1,0]),
       latitude_ci_high=float(ci[1,1]),weighted_r2=float(fit.rsquared),n_stations=len(d))

def moran_i(values,lat,lon):
    n=len(values); rad=np.pi/180; dist=6371*np.arccos(np.clip(np.sin(lat[:,None]*rad)*np.sin(lat[None,:]*rad)+
      np.cos(lat[:,None]*rad)*np.cos(lat[None,:]*rad)*np.cos((lon[:,None]-lon[None,:])*rad),-1,1))
    W=np.zeros_like(dist); mask=(dist>0)&(dist<1200); W[mask]=1/np.maximum(dist[mask],1)
    W=W/np.maximum(W.sum(axis=1,keepdims=True),1e-12); z=values-values.mean()
    return float(n/np.maximum(W.sum(),1e-12)*(z@W@z)/max(z@z,1e-12)),W

def main():
    d=station_trends(); d.to_csv(STATION_OUT,index=False)
    rng=np.random.default_rng(SEED); results=[]; bootrows=[]
    for outcome in ['full_bloom_trend_days_decade','duration_trend_days_decade']:
      scenarios={'all_stations':d,'without_Hokkaido':d[d.latitude<42],
        'without_Okinawa':d[d.latitude>27], 'central_30_to_42N':d[d.latitude.between(30,42)]}
      for scenario,sample in scenarios.items():
        fit,summary=wls_fit(sample,outcome)
        resid=np.asarray(fit.resid,float)
        I,W=moran_i(resid,sample.latitude.to_numpy(),sample.longitude.to_numpy())
        exceed=0; z=resid-resid.mean()
        for _ in range(N_PERM):
          perm=rng.permutation(z); ip=float(len(z)/W.sum()*(perm@W@perm)/max(perm@perm,1e-12))
          exceed += abs(ip)>=abs(I)
        results.append(dict(outcome=outcome,scenario=scenario,**summary,
          moran_residual_I=I,moran_permutation_p=(exceed+1)/(N_PERM+1),
          hac_note='station slope SE uses observed-row HAC lag 3; sensitivity for gaps'))
      # Spatial block bootstrap for full station set: resample occupied 3-degree
      # latitude x 4-degree longitude cells, preserving all sites per cell.
      full=d.copy(); full['spatial_block']=np.floor(full.latitude/3).astype(int).astype(str)+'_'+np.floor(full.longitude/4).astype(int).astype(str)
      blocks={b:g for b,g in full.groupby('spatial_block')}; keys=list(blocks)
      estimates=[]
      for _ in range(N_BOOT):
        chosen=rng.choice(keys,size=len(keys),replace=True)
        sample=pd.concat([blocks[k] for k in chosen],ignore_index=True)
        _,res=wls_fit(sample,outcome); estimates.append(res['latitude_slope'])
      bootrows.append(dict(outcome=outcome,bootstrap_blocks=len(keys),draws=N_BOOT,
        latitude_slope_q025=np.quantile(estimates,.025),latitude_slope_median=np.median(estimates),
        latitude_slope_q975=np.quantile(estimates,.975)))
    res=pd.DataFrame(results); boot=pd.DataFrame(bootrows)
    res.to_csv(OUT,index=False); boot.to_csv(BOOT_OUT,index=False)
    fig,ax=plt.subplots(figsize=(8,4.8),constrained_layout=True)
    outcomes=[('full_bloom_trend_days_decade','Full-bloom trend',1),
              ('duration_trend_days_decade','Duration trend',0)]
    for outcome,label,y in outcomes:
      r=res[(res.outcome==outcome)&(res.scenario=='all_stations')].iloc[0]
      b=boot[boot.outcome==outcome].iloc[0]
      ax.errorbar(r.latitude_slope,y+.08,
        xerr=[[r.latitude_slope-r.latitude_ci_low],[r.latitude_ci_high-r.latitude_slope]],
        fmt='o',color='#d97721',capsize=4,label='Weighted HC3 95% CI' if y==1 else None)
      ax.errorbar(b.latitude_slope_median,y-.08,
        xerr=[[b.latitude_slope_median-b.latitude_slope_q025],[b.latitude_slope_q975-b.latitude_slope_median]],
        fmt='s',color='#27648f',capsize=4,label='Spatial-block bootstrap 95% interval' if y==1 else None)
    ax.axvline(0,color='0.35',ls='--',lw=1); ax.set_yticks([1,0],['Full-bloom trend','Duration trend'])
    ax.set_ylim(-.45,1.45)
    ax.set_xlabel('Latitude slope (days per decade per degree)')
    ax.set_title('Spatially robust uncertainty for station-trend gradients')
    ax.grid(axis='x',alpha=.2); ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.18),ncol=2)
    fig.savefig(FIG,dpi=180); plt.close(fig)
    print('Weighted latitude regressions:')
    print(res[['outcome','scenario','n_stations','latitude_slope','latitude_ci_low','latitude_ci_high','weighted_r2','moran_residual_I','moran_permutation_p']].round(4).to_string(index=False))
    print('\nSpatial-block bootstrap:'); print(boot.round(4).to_string(index=False))
    print(f'Wrote {OUT.relative_to(ROOT)}, {STATION_OUT.relative_to(ROOT)}, {BOOT_OUT.relative_to(ROOT)}, {FIG.relative_to(ROOT)}')

if __name__=='__main__': main()
