"""Nested chronological and leave-one-station-out validation for both blooms.

Reuses the established daily forcing/chilling candidates, but builds separate
first- and full-bloom records so thresholds are never shared across stages.
Thermal parameters are selected on each training fold only.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from jma_chill_forcing_candidates import (  # noqa: E402
    PHENOLOGY, STATIONS, MIN_DAILY_COVERAGE, NO_CROSSING_DOY,
    CHILL_THRESHOLDS, BASE_TEMPERATURES, FORCING_THRESHOLDS,
    read_daily, season_arrays, predictions_for_params, rmse,
    chill_completion_index, normalized_doy)
from validate_chill_forcing_models import temp_fit_predict, species_group

OUT=ROOT/'data/thermal_models_both_stages_scores.csv'
PRED=ROOT/'data/thermal_models_both_stages_predictions.csv'
SPLITS=[('through_1980',1980,1981,1994),('through_1990',1990,1991,2005),
        ('through_2005',2005,2006,2024)]

def fast_fit(records,kind):
    """Grid search by accumulating heat once per record/parameter pair."""
    actual=np.asarray([r['actual_doy'] for r in records],float)
    chills=CHILL_THRESHOLDS if kind=='sequential_chill_forcing' else [None]
    best=None; thresholds=np.asarray(FORCING_THRESHOLDS,float)
    for chill in chills:
      for base in BASE_TEMPERATURES:
        matrix=[]
        for r in records:
          dates=r['dates']; temps=r['temps']
          feb=int(np.flatnonzero((dates.year==r['year'])&(dates.month==2))[0])
          start=feb
          if chill is not None:
            end=chill_completion_index(temps,int(chill))
            if end is None:
              matrix.append(np.full(len(thresholds),NO_CROSSING_DOY)); continue
            start=max(start,end+1)
          heat=np.maximum(temps[start:]-float(base),0.)
          heat=np.where(np.isfinite(heat),heat,0.)
          cumulative=np.cumsum(heat)
          ix=np.searchsorted(cumulative,thresholds,side='left')
          doys=np.full(len(thresholds),NO_CROSSING_DOY)
          valid=ix<len(cumulative)
          if valid.any():
            for j,pos in zip(np.flatnonzero(valid),ix[valid]):
              doys[j]=normalized_doy(dates[start+int(pos)])
          matrix.append(doys)
        pred=np.asarray(matrix).T
        errors=np.sqrt(np.mean((pred-actual[None,:])**2,axis=1))
        j=int(np.argmin(errors))
        if best is None or errors[j]<best['rmse']:
          best=dict(kind=kind,chill_threshold=chill,base_temp=float(base),
             heat_threshold=float(thresholds[j]),rmse=float(errors[j]),prediction=pred[j])
    return best

def make_records():
    daily=read_daily(); ph=pd.read_csv(PHENOLOGY,parse_dates=['First_DT','Full_DT'])
    ph=ph.loc[ph['Site Name'].isin(STATIONS)].copy()
    ph['Year']=pd.to_numeric(ph.Year,errors='coerce').astype(int)
    ph=ph.loc[ph.Year.between(1953,2024)]
    weather={s:g.sort_values('Date') for s,g in daily.groupby('Site Name')}
    result={}
    for station in STATIONS:
      w=weather.get(station)
      if w is None: continue
      for stage,date_col,doy_col in [('First bloom','First_DT','First_DOY'),('Full bloom','Full_DT','Full_DOY')]:
        records=[]
        selected=ph.loc[ph['Site Name'].eq(station)].sort_values('Year')
        for _,row in selected.iterrows():
          if pd.isna(row[date_col]) or pd.isna(row[doy_col]): continue
          year=int(row.Year); dates,temps,cov,cold,spring=season_arrays(w,year)
          if cov<MIN_DAILY_COVERAGE: continue
          mask=(dates.year==year)&np.isin(dates.month,[2,3])
          t=float(np.nanmean(temps[mask]))
          if not np.isfinite(t): continue
          records.append(dict(station=station,year=year,actual_doy=float(row[doy_col]),
             feb_mar_temp=t,dates=dates,temps=temps,species=str(row.get('Species','')),
             latitude=float(row.get('Latitude',np.nan))))
        if records: result[(station,stage)]=records
    return result

def add(scores,preds,validation,split,station,group,stage,model,train,test,pred,params=None):
    params=params or {}; actual=np.array([r['actual_doy'] for r in test],float)
    scores.append(dict(validation=validation,split=split,heldout_station=station,
      species_group=group,bloom_stage=stage,model=model,n_train=len(train),n_test=len(test),
      test_start_year=min(r['year'] for r in test),test_end_year=max(r['year'] for r in test),
      test_rmse_days=rmse(actual,np.asarray(pred,float)),
      censored_after_may_n=int(np.sum(np.asarray(pred)>=NO_CROSSING_DOY)),**params))
    for r,p in zip(test,pred):
      preds.append(dict(validation=validation,split=split,heldout_station=station,
        species_group=group,bloom_stage=stage,model=model,year=r['year'],
        actual_bloom_doy=r['actual_doy'],predicted_bloom_doy=float(p),**params))

def main():
    by=make_records(); scores=[]; predictions=[]
    for (station,stage),records in by.items():
      group=species_group(records)
      for split,train_end,test_start,test_end in SPLITS:
        train=[r for r in records if r['year']<=train_end]
        test=[r for r in records if test_start<=r['year']<=test_end]
        if len(train)<25 or len(test)<8: continue
        train_y=np.array([r['actual_doy'] for r in train])
        _,temp_pred,_=temp_fit_predict(train,test)
        add(scores,predictions,'chronological',split,station,group,stage,
            'Feb-Mar temperature only',train,test,temp_pred)
        for kind,label in [('forcing_only','Forcing only'),('sequential_chill_forcing','Sequential chill + forcing')]:
          fit=fast_fit(train,kind)
          test_pred=predictions_for_params(test,kind,fit['base_temp'],fit['heat_threshold'],fit['chill_threshold'])
          params={'chill_threshold_days':fit['chill_threshold'],'forcing_base_c':fit['base_temp'],
                  'forcing_threshold_degree_days':fit['heat_threshold']}
          add(scores,predictions,'chronological',split,station,group,stage,label,train,test,test_pred,params)
    # Leave one station out, stage-matched, within the working species groups.
    for (heldout,stage),test in by.items():
      group=species_group(test)
      train=[r for (site,st),rs in by.items() if site!=heldout and st==stage and species_group(rs)==group for r in rs]
      if len(train)<25: continue
      _,temp_pred,_=temp_fit_predict(train,test)
      add(scores,predictions,'leave_one_station_out','LOSO',heldout,group,stage,
          'Pooled Feb-Mar temperature only',train,test,temp_pred)
      for kind,label in [('forcing_only','Forcing only'),('sequential_chill_forcing','Sequential chill + forcing')]:
        fit=fast_fit(train,kind)
        pred=predictions_for_params(test,kind,fit['base_temp'],fit['heat_threshold'],fit['chill_threshold'])
        params={'chill_threshold_days':fit['chill_threshold'],'forcing_base_c':fit['base_temp'],
                'forcing_threshold_degree_days':fit['heat_threshold']}
        add(scores,predictions,'leave_one_station_out','LOSO',heldout,group,stage,label,train,test,pred,params)
    score=pd.DataFrame(scores); pred=pd.DataFrame(predictions)
    score.to_csv(OUT,index=False); pred.to_csv(PRED,index=False)
    print('Median held-out RMSE (days):')
    print(score.groupby(['validation','bloom_stage','model']).test_rmse_days.median().round(3).to_string())
    print('\nChronological selected-parameter ranges (fold stability, not CIs):')
    chrono=score[score.validation.eq('chronological')]
    print(chrono.groupby(['bloom_stage','model'])[['chill_threshold_days','forcing_base_c','forcing_threshold_degree_days']].agg(['min','max']).round(1).to_string())
    print(f'Wrote {OUT.relative_to(ROOT)} and {PRED.relative_to(ROOT)}')

if __name__=='__main__': main()
