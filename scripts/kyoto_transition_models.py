"""Compare linear, segmented, and smooth-transition models for Kyoto series.

The long reconstructed March-temperature series is included for descriptive
comparison only; it is not independent of flowering evidence. Bootstrap
intervals are conditional residual-bootstrap intervals and do not model
long-range dependence. The instrumental-temperature slope analysis uses a
fixed chronological split; all model fitting, including transition timing,
uses training years only.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.special import expit

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
OUT=DATA/'kyoto_transition_models.csv'
BOOT_OUT=DATA/'kyoto_transition_bootstrap.csv'
SLOPE_OUT=DATA/'kyoto_temperature_slope_transition.csv'
SLOPE_PRED_OUT=DATA/'kyoto_temperature_slope_transition_predictions.csv'
N_BOOT=1000
SEED=20261007
SLOPE_TRAIN_END=1980
SLOPE_CUTOFFS=[1960,1970,1980,1990]
SLOPE_BLOCK_LEN=5
SLOPE_BOOT=2000

def fit_linear(x,y):
    z=(x-x.mean())/100.; X=np.column_stack([np.ones(len(x)),z])
    beta=np.linalg.lstsq(X,y,rcond=None)[0]; pred=X@beta
    return pred,{'intercept':beta[0],'linear_slope_per_century':beta[1]}

def fit_segmented(x,y):
    best=None
    for br in np.unique(x)[10:-10]:
      h=np.maximum(x-br,0)/100.; z=(x-x.mean())/100.
      X=np.column_stack([np.ones(len(x)),z,h]); beta=np.linalg.lstsq(X,y,rcond=None)[0]
      pred=X@beta; rss=float(np.sum((y-pred)**2))
      if best is None or rss<best[0]: best=(rss,pred,br,beta)
    rss,pred,br,beta=best
    return pred,{'break_year':float(br),'pre_break_slope_per_century':float(beta[1]),
                 'post_break_slope_per_century':float(beta[1]+beta[2])}

def smooth_fit(x,y,start=None):
    span=float(x.max()-x.min()); center=float(x.mean())
    z=(x-center)/100.
    lin=np.linalg.lstsq(np.column_stack([np.ones(len(x)),z]),y,rcond=None)[0]
    lower=[-np.inf,-np.inf,-np.inf,float(x.min()),np.log(1.)]
    upper=[np.inf,np.inf,np.inf,float(x.max()),np.log(max(span*2,2.))]
    def predict(p): return p[0]+p[1]*z+p[2]*expit((x-p[3])/np.exp(p[4]))
    if start is None:
      starts=[]
      for mid0 in np.quantile(x,[.25,.5,.75]):
        c0=float(np.median(y[x>=mid0])-np.median(y[x<mid0]))
        for scale0 in (max(span/25,2.),max(span/10,5.),max(span/4,10.)):
          starts.append([lin[0],lin[1],c0,float(mid0),np.log(scale0)])
    else: starts=[np.asarray(start,float)]
    fits=[least_squares(lambda p:predict(p)-y,p0,bounds=(lower,upper),max_nfev=3000)
          for p0 in starts]
    fit=min(fits,key=lambda f:float(np.sum(f.fun**2)))
    p=fit.x; scale=float(np.exp(p[4])); pred=predict(p)
    return pred,{'transition_midpoint_year':float(p[3]),'transition_scale_years':scale,
      'transition_10_90_duration_years':float(4.394449*scale),
      'baseline_slope_per_century':float(p[1]),'transition_amplitude':float(p[2]),
      'midpoint_slope_contribution_per_century':float(p[2]/(4*scale)*100)},p

def metrics(y,pred,k):
    n=len(y); rss=max(float(np.sum((y-pred)**2)),1e-12)
    aic=n*np.log(rss/n)+2*k
    aicc=aic+2*k*(k+1)/max(n-k-1,1)
    bic=n*np.log(rss/n)+k*np.log(n)
    return rss,aicc,bic

def fit_bloom_temperature_models(year,temp,bloom,train_end=SLOPE_TRAIN_END):
    """Fit trend-only, constant-slope, and smooth-slope models on early years."""
    train=year<=train_end
    test=year>train_end
    if train.sum()<30 or test.sum()<10:
      raise ValueError(f'Insufficient years around split: train={train.sum()}, test={test.sum()}')
    xcenter=float(np.mean(year[train])); tcenter=float(np.mean(temp[train]))
    z=(year-xcenter)/100.; tc=temp-tcenter
    Xtrend=np.column_stack([np.ones(train.sum()),z[train]])
    btrend=np.linalg.lstsq(Xtrend,bloom[train],rcond=None)[0]
    Xconst=np.column_stack([np.ones(train.sum()),z[train],tc[train]])
    bconst=np.linalg.lstsq(Xconst,bloom[train],rcond=None)[0]

    # beta(year)=beta_early + delta_beta * logistic((year-midpoint)/scale).
    # Bounds keep transition parameters in the training interval and avoid a
    # practically flat transition being mistaken for a localized change.
    lower=[-np.inf,-np.inf,-np.inf,-np.inf,float(year[train].min()+10),np.log(1.)]
    upper=[np.inf,np.inf,np.inf,np.inf,float(year[train].max()-10),np.log(50.)]
    def pred_smooth(p,yy,tt):
      ramp=expit((yy-p[4])/np.exp(p[5]))
      return p[0]+p[1]*(yy-xcenter)/100.+(p[2]+p[3]*ramp)*(tt-tcenter)
    starts=[]
    for midpoint in np.quantile(year[train],[.25,.5,.75]):
      for scale in [5.,15.,30.]:
        starts.append([bconst[0],bconst[1],bconst[2],0.,float(midpoint),np.log(scale)])
    fits=[least_squares(lambda p:pred_smooth(p,year[train],temp[train])-bloom[train],
                        p0,bounds=(lower,upper),max_nfev=5000) for p0 in starts]
    smooth=min(fits,key=lambda f:float(np.sum(f.fun**2)))
    p=smooth.x
    names=['trend_only','constant_temperature_slope','smooth_time_varying_slope']
    predictions={
      names[0]: btrend[0]+btrend[1]*z,
      names[1]: bconst[0]+bconst[1]*z+bconst[2]*tc,
      names[2]: pred_smooth(p,year,temp),
    }
    pars={
      'training_cutoff_year':int(train_end),
      'training_start_year':int(year[train].min()),'training_end_year':int(year[train].max()),
      'test_start_year':int(year[test].min()),'test_end_year':int(year[test].max()),
      'trend_only_slope_days_per_century':float(btrend[1]),
      'constant_temp_slope_days_per_C':float(bconst[2]),
      'smooth_early_temp_slope_days_per_C':float(p[2]),
      'smooth_late_temp_slope_days_per_C':float(p[2]+p[3]),
      'smooth_transition_midpoint_year':float(p[4]),
      'smooth_transition_10_90_duration_years':float(4.394449*np.exp(p[5])),
    }
    rows=[]; predrows=[]
    for name,yhat in predictions.items():
      err=bloom[test]-yhat[test]
      rows.append({'model':name,'n_train':int(train.sum()),'n_test':int(test.sum()),
                   'rmse_test_days':float(np.sqrt(np.mean(err**2))),
                   'mae_test_days':float(np.mean(np.abs(err))),**pars})
      for i in np.flatnonzero(test):
        predrows.append({'training_cutoff_year':int(train_end),'year':int(year[i]),
                         'observed_bloom_DOY':float(bloom[i]),
                         'observed_March_temperature_C':float(temp[i]),
                         'model':name,'predicted_bloom_DOY':float(yhat[i]),
                         'error_days':float(bloom[i]-yhat[i])})

    # Paired moving-block bootstrap of held-out squared-error differences.
    # It conditions on the fitted models and therefore omits training-fit
    # uncertainty; this limitation is recorded in the output and research log.
    test_idx=np.flatnonzero(test); err_const=bloom[test]-predictions[names[1]][test]
    err_smooth=bloom[test]-predictions[names[2]][test]
    rng=np.random.default_rng(SEED+1+int(train_end)); n=len(test_idx); b=SLOPE_BLOCK_LEN
    starts=np.arange(max(n-b+1,1)); reps=[]
    for _ in range(SLOPE_BOOT):
      chunks=[]
      while sum(len(c) for c in chunks)<n:
        s=int(rng.choice(starts)); chunks.extend([np.arange(s,min(s+b,n))])
      ix=np.concatenate(chunks)[:n]
      reps.append(np.sqrt(np.mean(err_smooth[ix]**2))-np.sqrt(np.mean(err_const[ix]**2)))
    ci=np.quantile(reps,[.025,.5,.975])
    boot_summary={'smooth_minus_constant_rmse_block_bootstrap_2.5pct':float(ci[0]),
                  'smooth_minus_constant_rmse_block_bootstrap_median':float(ci[1]),
                  'smooth_minus_constant_rmse_block_bootstrap_97.5pct':float(ci[2]),
                  'bootstrap_block_years':b,'bootstrap_replicates':SLOPE_BOOT}
    for row in rows: row.update(boot_summary)
    return pd.DataFrame(rows),pd.DataFrame(predrows)

def main():
    flower=pd.read_csv(DATA/'kyoto2010flower.txt',comment='#',sep='\t')
    temp=pd.read_csv(DATA/'kyoto2010temp.txt',comment='#',sep='\t')
    datasets=[]
    for label,frame,col in [('Bloom DOY',flower,'DOY'),('March temperature reconstruction',temp,'temprec'),('Observed March temperature',temp,'tempobs')]:
      d=frame[['age_CE',col]].copy(); d.columns=['year','value']; d['value']=pd.to_numeric(d.value,errors='coerce')
      d=d.dropna(); d=d.loc[d.value>-100].sort_values('year')
      datasets.append((label,d.year.to_numpy(float),d.value.to_numpy(float)))
    # Pair instrumental March temperature with the Kyoto full-bloom record.
    bloom=flower[['age_CE','DOY']].copy(); observed=temp[['age_CE','tempobs']].copy()
    bloom['DOY']=pd.to_numeric(bloom.DOY,errors='coerce')
    observed['tempobs']=pd.to_numeric(observed.tempobs,errors='coerce')
    paired=bloom.merge(observed,on='age_CE').dropna()
    paired=paired.loc[paired.tempobs>-100].sort_values('age_CE')
    years=paired.age_CE.to_numpy(float); temperatures=paired.tempobs.to_numpy(float)
    bloom_doy=paired.DOY.to_numpy(float)
    fits=[fit_bloom_temperature_models(years,temperatures,bloom_doy,cutoff)
          for cutoff in SLOPE_CUTOFFS]
    slope_scores=pd.concat([fit[0] for fit in fits],ignore_index=True)
    slope_predictions=pd.concat([fit[1] for fit in fits],ignore_index=True)
    slope_scores.to_csv(SLOPE_OUT,index=False); slope_predictions.to_csv(SLOPE_PRED_OUT,index=False)
    print(f'\nBloom-temperature chronological holdout ({len(paired)} overlapping years):')
    print(slope_scores[['training_cutoff_year','model','n_train','n_test','rmse_test_days','mae_test_days',
                        'constant_temp_slope_days_per_C','smooth_early_temp_slope_days_per_C',
                        'smooth_late_temp_slope_days_per_C','smooth_transition_midpoint_year',
                        'smooth_transition_10_90_duration_years',
                        'smooth_minus_constant_rmse_block_bootstrap_2.5pct',
                        'smooth_minus_constant_rmse_block_bootstrap_97.5pct']].round(3).to_string(index=False))
    rng=np.random.default_rng(SEED); result=[]; bootrows=[]
    for label,x,y in datasets:
      lp,lpar=fit_linear(x,y); sp,spar=fit_segmented(x,y); tp,tpar,tpfit=smooth_fit(x,y)
      for name,pred,pars,k in [('linear',lp,lpar,2),('estimated_breakpoint',sp,spar,4),('smooth_transition',tp,tpar,5)]:
        rss,aicc,bic=metrics(y,pred,k)
        result.append(dict(series=label,n=len(y),start_year=int(x.min()),end_year=int(x.max()),model=name,
                           rss=rss,AICc=aicc,BIC=bic,**pars))
      fitted=tp; residual=y-fitted
      # Refit parametric form to residual-bootstrap samples, conditioning on actual sampling years.
      for b in range(N_BOOT):
        yb=fitted+rng.choice(residual,size=len(residual),replace=True)
        _,bp,_=smooth_fit(x,yb,start=tpfit)
        bootrows.append(dict(series=label,bootstrap=b,midpoint_year=bp['transition_midpoint_year'],
          transition_10_90_duration_years=bp['transition_10_90_duration_years'],
          midpoint_slope_contribution_per_century=bp['midpoint_slope_contribution_per_century']))
    res=pd.DataFrame(result); boot=pd.DataFrame(bootrows)
    res.to_csv(OUT,index=False); boot.to_csv(BOOT_OUT,index=False)
    print('Model comparison (lower AICc preferred):')
    print(res[['series','n','model','AICc','BIC','break_year','transition_midpoint_year','transition_10_90_duration_years']].round(2).to_string(index=False))
    print('\nConditional residual-bootstrap 95% intervals:')
    print(boot.groupby('series')[['midpoint_year','transition_10_90_duration_years','midpoint_slope_contribution_per_century']].quantile([.025,.5,.975]).round(2).to_string())
    print(f'Wrote {OUT.relative_to(ROOT)}, {BOOT_OUT.relative_to(ROOT)}, '
          f'{SLOPE_OUT.relative_to(ROOT)}, and {SLOPE_PRED_OUT.relative_to(ROOT)}')

if __name__=='__main__': main()
