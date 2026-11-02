"""Fit one shared R(T) curve with ordered station-specific bloom thresholds."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fit_daily_thermal_response import (  # noqa: E402
    fit_law, rate_values, records_by_stage, start_index, thresholds, predict,
)
from validate_daily_thermal_baseline import fit_predict  # noqa: E402

SCORES = ROOT / "data/shared_two_threshold_scores.csv"
PREDICTIONS = ROOT / "data/shared_two_threshold_predictions.csv"
CURVES = ROOT / "data/shared_two_threshold_curves.csv"
ORDER = ROOT / "data/shared_two_threshold_order_check.csv"
SPLITS = [(1980, 1981, 1994), (1990, 1991, 2005), (2005, 2006, 2024)]
LABELS = {"degree_day":"Calibrated degree-day", "q10_exponential":"Q10 exponential",
          "sigmoid":"Sigmoid response", "monotone_spline":"Learned monotone spline"}


def tag(records):
    return [dict(r, original_station=r["station"],
                 station=f"{r['station']}::{r['stage']}") for r in records]


def train_models(records):
    return fit_law(tag(records))


def stage_thresholds(model, records):
    tagged = tag(records)
    by_group, _ = thresholds(model, tagged)
    stage_values = {"First bloom":[], "Full bloom":[]}
    station_values = {}
    for key, value in by_group.items():
        site, stage = key.rsplit("::",1)
        stage_values[stage].append(value)
        station_values.setdefault(site,{})[stage] = value
    pooled = {stage:float(np.mean(values)) for stage,values in stage_values.items() if values}
    # Enforce the physical first < full order for the zero-local-year transfer.
    if "First bloom" in pooled and "Full bloom" in pooled:
        pooled["Full bloom"] = max(pooled["Full bloom"], pooled["First bloom"] + 1e-8)
    return station_values, pooled


def score_add(scores, predictions, validation, split, stage, site, model_name,
              train, test, pred, fit):
    actual = np.array([r["actual_doy"] for r in test])
    error = np.asarray(pred) - actual
    scores.append({
        "validation":validation,"split":split,"bloom_stage":stage,"heldout_station":site,
        "model":model_name,"response_law":fit.get("kind","linear"),
        "selected_start":fit.get("start",""),"n_train":len(train),"n_test":len(test),
        "test_start_year":min(r["year"] for r in test),"test_end_year":max(r["year"] for r in test),
        "test_rmse_days":float(np.sqrt(np.mean(error**2))),
        "test_mae_days":float(np.mean(np.abs(error))),"test_bias_days":float(np.mean(error)),
        "fit_objective":fit.get("objective",np.nan),
    })
    for row,value in zip(test,pred):
        predictions.append({"validation":validation,"split":split,"bloom_stage":stage,
                            "heldout_station":site,"station":row["station"],"year":row["year"],
                            "model":model_name,"actual_doy":row["actual_doy"],
                            "predicted_doy":float(value),"selected_start":fit.get("start","")})


def main():
    by_stage = records_by_stage()
    all_records = by_stage["First bloom"] + by_stage["Full bloom"]
    stations = sorted({r["station"] for r in all_records})
    score_rows, prediction_rows, curve_rows, order_rows = [], [], [], []
    for train_end,test_start,test_end in SPLITS:
        train = [r for r in all_records if r["year"] <= train_end]
        models = train_models(train)
        local_f = {kind:stage_thresholds(model,train)[0] for kind,model in models.items()}
        for kind, station_values in local_f.items():
            diffs=[values["Full bloom"]-values["First bloom"] for values in station_values.values()
                   if "Full bloom" in values and "First bloom" in values]
            order_rows.append({"validation":"chronological","split":f"through_{train_end}",
                               "response_law":kind,"n_stations":len(diffs),
                               "ordered_stations":sum(d>0 for d in diffs),
                               "min_full_minus_first_threshold":min(diffs) if diffs else np.nan})
        for station in stations:
            for stage in ["First bloom","Full bloom"]:
                local_train = [r for r in train if r["station"]==station and r["stage"]==stage]
                test = [r for r in all_records if r["station"]==station and r["stage"]==stage
                        and test_start <= r["year"] <= test_end]
                if len(local_train)<25 or len(test)<8:
                    continue
                baseline = fit_predict(local_train,test,False)[0]
                score_add(score_rows,prediction_rows,"chronological",f"through_{train_end}",
                          stage,station,"Station Feb-Mar linear",local_train,test,baseline,{})
                for kind,model in models.items():
                    fstar = local_f[kind].get(station,{}).get(stage)
                    if fstar is None:
                        continue
                    predictions = [predict(model,row,fstar) for row in test]
                    score_add(score_rows,prediction_rows,"chronological",f"through_{train_end}",
                              stage,station,LABELS[kind],train,test,predictions,model)
        for kind,model in models.items():
            for temp in np.arange(-20.,31.,1.):
                curve_rows.append({"validation":"chronological","split":f"through_{train_end}",
                                   "temperature_c":temp,"rate":float(rate_values(model,np.array([temp]))[0]),
                                   "response_law":kind,"start":model["start"],
                                   "objective":model["objective"]})

    for heldout in stations:
        train = [r for r in all_records if r["station"]!=heldout]
        test_site = [r for r in all_records if r["station"]==heldout]
        models=train_models(train)
        pooled_f={kind:stage_thresholds(model,train)[1] for kind,model in models.items()}
        for kind, values in pooled_f.items():
            order_rows.append({"validation":"leave_one_station_out","split":heldout,
                               "response_law":kind,"n_stations":1,
                               "ordered_stations":int(values.get("Full bloom",0)>values.get("First bloom",0)),
                               "min_full_minus_first_threshold":values.get("Full bloom",np.nan)-values.get("First bloom",np.nan)})
        for stage in ["First bloom","Full bloom"]:
            train_stage=[r for r in train if r["stage"]==stage]
            test=[r for r in test_site if r["stage"]==stage]
            if len(test)<20:
                continue
            baseline=fit_predict(train_stage,test,True)[0]
            score_add(score_rows,prediction_rows,"leave_one_station_out","LOSO",stage,heldout,
                      "Pooled Feb-Mar temperature + latitude",train_stage,test,baseline,{})
            for kind,model in models.items():
                fstar=pooled_f[kind].get(stage)
                if fstar is None:
                    continue
                pred=[predict(model,row,fstar) for row in test]
                score_add(score_rows,prediction_rows,"leave_one_station_out","LOSO",stage,heldout,
                          LABELS[kind],train,test,pred,model)
        for kind,model in models.items():
            for temp in np.arange(-20.,31.,1.):
                curve_rows.append({"validation":"leave_one_station_out","split":heldout,
                                   "temperature_c":temp,"rate":float(rate_values(model,np.array([temp]))[0]),
                                   "response_law":kind,"start":model["start"],
                                   "objective":model["objective"]})

    scores=pd.DataFrame(score_rows)
    scores.to_csv(SCORES,index=False)
    pd.DataFrame(prediction_rows).to_csv(PREDICTIONS,index=False)
    pd.DataFrame(curve_rows).to_csv(CURVES,index=False)
    pd.DataFrame(order_rows).to_csv(ORDER,index=False)
    print("Median RMSE, shared R(T) with stage-specific ordered thresholds:")
    print(scores.groupby(["validation","bloom_stage","model"])["test_rmse_days"].median().round(3).to_string())
    print(f"\nWrote scores, predictions, response curves, and threshold-order checks under data/.")


if __name__ == "__main__":
    main()
