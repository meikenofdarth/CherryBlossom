"""Partial-pooling and out-of-fold mechanism check for bloom duration.

The panel model estimates whether the duration-temperature slope varies with
latitude. Calendar-year block resampling retains common year shocks across
stations. A separate check asks whether cross-validated stage-specific thermal
predictions reproduce the observed station-wise duration-slope pattern.
"""
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
PANEL_OUT=DATA/'duration_regional_model.csv'
BOOT_OUT=DATA/'duration_latitude_block_bootstrap.csv'
SLOPE_OUT=DATA/'duration_thermal_oof_slopes.csv'
SLOPE_PLOT=ROOT/'plots'/'duration_thermal_oof_slopes.png'
N_BOOT=1000
SEED=20261008
BLOCK=5

def block_boot_interaction(d,rng):
    years=np.arange(int(d.Year.min()),int(d.Year.max())+1)
    by={y:d.loc[d.Year.eq(y)] for y in years}
    stations=sorted(d['Site Name'].unique()); si={s:i for i,s in enumerate(stations)}
    estimates=[]; span=len(years)
    for _ in range(N_BOOT):
      chunks=[]; pseudo=[]; new_year=0
      while len(chunks)<len(years):
        start=int(rng.integers(span))
        for off in range(min(BLOCK,span)):
          original=int(years[(start+off)%span]); q=by[original]
          if len(q):
            chunks.append(q); pseudo.extend([new_year]*len(q))
          new_year+=1
      sample=pd.concat(chunks,ignore_index=True)
      if len(sample)>len(d)*2: sample=sample.iloc[:len(d)*2]
      pseudo=np.asarray(pseudo[:len(sample)],int)
      # Absorb station and resampled-calendar-year intercepts; estimate the
      # temperature-by-latitude slope with a compact least-squares design.
      sts=sample['Site Name'].map(si).to_numpy(int)
      st_dum=np.eye(len(stations))[sts,1:]
      yrs=np.unique(pseudo); yi={y:i for i,y in enumerate(yrs)}
      yr_dum=np.eye(len(yrs))[[yi[y] for y in pseudo],1:]
      x=sample.temp_z.to_numpy(); lat=sample.lat_z.to_numpy()
      X=np.column_stack([np.ones(len(sample)),st_dum,yr_dum,x,x*lat])
      beta=np.linalg.lstsq(X,sample.Duration_Days.to_numpy(float),rcond=None)[0]
      estimates.append(float(beta[-1]))
    return np.asarray(estimates)

def fixed_effect_interaction(d):
    stations=sorted(d['Site Name'].unique()); si={s:i for i,s in enumerate(stations)}
    sts=d['Site Name'].map(si).to_numpy(int); st_dum=np.eye(len(stations))[sts,1:]
    years=sorted(d.Year.unique()); yi={y:i for i,y in enumerate(years)}
    yr_dum=np.eye(len(years))[[yi[y] for y in d.Year],1:]
    x=d.temp_z.to_numpy(); lat=d.lat_z.to_numpy()
    X=np.column_stack([np.ones(len(d)),st_dum,yr_dum,x,x*lat])
    return float(np.linalg.lstsq(X,d.Duration_Days.to_numpy(float),rcond=None)[0][-1])

def main():
    d=pd.read_csv(DATA/'station_year_weather_jma.csv',parse_dates=['First_DT','Full_DT'])
    d=d.loc[d.Main_Analysis_Eligible.fillna(False)].dropna(subset=['Duration_Days','Feb_Mar_Temp','Latitude','Year']).copy()
    d['temp_z']=(d.Feb_Mar_Temp-d.Feb_Mar_Temp.mean())/d.Feb_Mar_Temp.std()
    d['lat_z']=(d.Latitude-d.Latitude.mean())/d.Latitude.std()
    d['year_decade']=(d.Year-d.Year.mean())/10
    formula='Duration_Days ~ temp_z * lat_z + year_decade'
    with warnings.catch_warnings():
      warnings.simplefilter('ignore')
      fit=smf.mixedlm(formula,d,groups=d['Site Name'],re_formula='1 + temp_z').fit(reml=True,method='lbfgs',maxiter=2000)
    panel=[]
    for name in fit.fe_params.index:
      panel.append(dict(term=name,estimate=float(fit.fe_params[name]),std_error=float(fit.bse_fe[name]),
                        ci_low=float(fit.conf_int().loc[name,0]),ci_high=float(fit.conf_int().loc[name,1]),
                        model='random station intercept + temperature slope'))
    panel += [dict(term='n_station_years',estimate=len(d),std_error=np.nan,ci_low=np.nan,ci_high=np.nan,model='sample'),
              dict(term='n_stations',estimate=d['Site Name'].nunique(),std_error=np.nan,ci_low=np.nan,ci_high=np.nan,model='sample')]
    panel.append(dict(term='temp_z:lat_z',estimate=fixed_effect_interaction(d),std_error=np.nan,
                      ci_low=np.nan,ci_high=np.nan,model='two-way station/year fixed effects'))
    pd.DataFrame(panel).to_csv(PANEL_OUT,index=False)
    rng=np.random.default_rng(SEED); boot=block_boot_interaction(d,rng)
    pd.DataFrame({'bootstrap':np.arange(len(boot)),'temp_lat_interaction_z':boot}).to_csv(BOOT_OUT,index=False)
    print('Mixed model fixed effects:')
    print(pd.DataFrame(panel).query("model != 'sample'").round(4).to_string(index=False))
    print('Year-block bootstrap 95% interval for temp × latitude interaction:',
          np.quantile(boot,[.025,.5,.975]).round(4).tolist())

    # Stage-specific out-of-fold predictions -> predicted duration, paired by
    # station/year. Average repeat predictions for years appearing in >1 fold.
    pred=pd.read_csv(DATA/'thermal_models_both_stages_predictions.csv')
    pred=pred.query("validation == 'chronological' and model == 'Forcing only'")
    pred=(pred.groupby(['heldout_station','year','bloom_stage'],as_index=False)
          .predicted_bloom_doy.mean())
    wide=pred.pivot(index=['heldout_station','year'],columns='bloom_stage',values='predicted_bloom_doy').reset_index()
    wide['predicted_duration']=wide['Full bloom']-wide['First bloom']
    obs=pd.read_csv(DATA/'station_year_weather_jma.csv')
    obs=obs.dropna(subset=['Duration_Days','Feb_Mar_Temp'])
    merged=wide.merge(obs[['Site Name','Year','Duration_Days','Feb_Mar_Temp']],
                      left_on=['heldout_station','year'],right_on=['Site Name','Year'])
    rows=[]
    for station,g in merged.groupby('heldout_station'):
      if len(g)<8: continue
      actual=np.polyfit(g.Feb_Mar_Temp,g.Duration_Days,1)[0]
      predicted=np.polyfit(g.Feb_Mar_Temp,g.predicted_duration,1)[0]
      rows.append(dict(station=station,n_years=len(g),observed_duration_temp_slope=actual,
                       oof_thermal_duration_temp_slope=predicted,
                       signs_agree=np.sign(actual)==np.sign(predicted)))
    slopes=pd.DataFrame(rows); slopes.to_csv(SLOPE_OUT,index=False)
    corr=float(slopes[['observed_duration_temp_slope','oof_thermal_duration_temp_slope']].corr(method='spearman').iloc[0,1])
    fig,ax=plt.subplots(figsize=(7,6),constrained_layout=True)
    ax.scatter(slopes.observed_duration_temp_slope,slopes.oof_thermal_duration_temp_slope,
               color='#3873ac',s=55,alpha=.85)
    for _,r in slopes.iterrows():
      ax.annotate(r.station,(r.observed_duration_temp_slope,r.oof_thermal_duration_temp_slope),
                  xytext=(4,4),textcoords='offset points',fontsize=8)
    lo=min(slopes.observed_duration_temp_slope.min(),slopes.oof_thermal_duration_temp_slope.min())
    hi=max(slopes.observed_duration_temp_slope.max(),slopes.oof_thermal_duration_temp_slope.max())
    ax.plot([lo,hi],[lo,hi],color='0.4',ls='--',lw=1)
    ax.set(xlabel='Observed duration–temperature slope (days / °C)',
           ylabel='Out-of-fold thermal-model slope (days / °C)',
           title=f'Duration response by station (Spearman ρ={corr:.2f})')
    ax.grid(alpha=.2); fig.savefig(SLOPE_PLOT,dpi=180); plt.close(fig)
    print(f'OOF duration-slope sign agreement: {int(slopes.signs_agree.sum())}/{len(slopes)} stations; Spearman rho={corr:.3f}')
    print(f'Wrote {PANEL_OUT.relative_to(ROOT)}, {BOOT_OUT.relative_to(ROOT)}, {SLOPE_OUT.relative_to(ROOT)}, {SLOPE_PLOT.relative_to(ROOT)}')

if __name__=='__main__': main()
