"""Fit daily thermal-time response laws to JMA first/full bloom events.

The learned response is a smoothness-penalized monotone piecewise-linear
temperature curve. Competing laws are a fitted degree-day ramp, an exponential
(Q10-style) response, and a sigmoid. Each is selected using training events
only by minimizing within-station variation in accumulated thermal time at
observed bloom. Held-out scores evaluate first-passage date prediction.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize


ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
STATIONS_FILE = ROOT / "data/jma_daily_station_ids.csv"
SCORES = ROOT / "data/daily_thermal_response_scores.csv"
PREDICTIONS = ROOT / "data/daily_thermal_response_predictions.csv"
CURVES = ROOT / "data/daily_thermal_response_curves.csv"
KNOTS = np.array([-20., -10., -5., 0., 5., 10., 15., 20., 25., 30.])
STARTS = ["Nov-01", "Dec-01", "Jan-01", "Feb-01"]
MONTH_NUMBER = {"Jan": 1, "Feb": 2, "Nov": 11, "Dec": 12}
MIN_COVERAGE = .95
SPLITS = [(1980, 1981, 1994), (1990, 1991, 2005), (2005, 2006, 2024)]
NO_CROSSING_DOY = 152.0


def norm_doy(value):
    timestamp = pd.Timestamp(value)
    return 59.5 if (timestamp.month, timestamp.day) == (2, 29) else timestamp.timetuple().tm_yday - int(timestamp.is_leap_year and timestamp.month > 2)


def records_by_stage():
    station_names = pd.read_csv(STATIONS_FILE)["Site Name"].tolist()
    weather = pd.read_csv(DAILY)
    weather["Date"] = pd.to_datetime(weather["Date"], format="mixed", errors="coerce").dt.normalize()
    weather["Temp"] = pd.to_numeric(weather["Temp"], errors="coerce")
    weather = weather.dropna(subset=["Date", "Temp"])
    by_site = {site: part.set_index("Date")["Temp"] for site, part in weather.groupby("Site Name")}
    pheno = pd.read_csv(PHENOLOGY)
    for col in ["First_DT", "Full_DT"]:
        pheno[col] = pd.to_datetime(pheno[col], errors="coerce")
    pheno["Year"] = pd.to_numeric(pheno["Year"], errors="coerce")
    result = {"First bloom": [], "Full bloom": []}

    for site in station_names:
        if site not in by_site:
            continue
        source = by_site[site]
        rows = pheno[pheno["Site Name"].eq(site)]
        for _, obs in rows.iterrows():
            if pd.isna(obs["Year"]):
                continue
            year = int(obs["Year"])
            if year < 1953 or year > 2024:
                continue
            season_dates = pd.date_range(f"{year-1}-11-01", f"{year}-05-31", freq="D")
            raw = source.reindex(season_dates).to_numpy(dtype=float)
            coverage = float(np.isfinite(raw).mean())
            if coverage < MIN_COVERAGE:
                continue
            # Short gaps are linearly interpolated; coverage is retained above
            # so the imputation does not hide incomplete source months.
            temp = pd.Series(raw).interpolate(limit_direction="both").to_numpy()
            febmar = (season_dates.year == year) & np.isin(season_dates.month, [2, 3])
            t = float(np.mean(temp[febmar]))
            for stage, date_col, doy_col in [
                ("First bloom", "First_DT", "First_DOY"),
                ("Full bloom", "Full_DT", "Full_DOY"),
            ]:
                event = obs[date_col]
                if pd.isna(event) or pd.isna(obs[doy_col]):
                    continue
                event = pd.Timestamp(event).normalize()
                if event not in season_dates:
                    continue
                event_index = int(season_dates.get_loc(event))
                result[stage].append({
                    "station": site, "year": year, "stage": stage,
                    "actual_doy": float(obs[doy_col]), "event_index": event_index,
                    "temps": temp, "dates": season_dates.to_numpy(),
                    "feb_mar_temp": t, "latitude": float(obs["Latitude"]),
                    "coverage": coverage, "species": str(obs.get("Species", "")),
                })
    return result


def exposure(temps, event_index, start_index):
    values = temps[start_index:event_index + 1]
    lo = np.searchsorted(KNOTS, values, side="right") - 1
    lo = np.clip(lo, 0, len(KNOTS) - 2)
    frac = np.clip((values - KNOTS[lo]) / (KNOTS[lo + 1] - KNOTS[lo]), 0., 1.)
    accum = np.bincount(lo, weights=1. - frac, minlength=len(KNOTS))
    accum += np.bincount(lo + 1, weights=frac, minlength=len(KNOTS))
    return accum


def start_index(record, start):
    year = record["year"]
    month_name, day = start.split("-")
    month, day = MONTH_NUMBER[month_name], int(day)
    start_date = np.datetime64(f"{year-1 if month >= 11 else year}-{month:02d}-{day:02d}")
    return int(np.searchsorted(record["dates"], start_date))


def rate_values(model, temps):
    kind = model["kind"]
    if kind == "monotone_spline":
        return np.interp(temps, KNOTS, model["rates"])
    if kind == "degree_day":
        return np.maximum(temps - model["base_c"], 0.)
    if kind == "q10_exponential":
        return np.exp(np.clip(model["beta"] * (temps - 10.), -40, 40))
    if kind == "sigmoid":
        z = np.clip(model["slope"] * (temps - model["midpoint_c"]), -40, 40)
        return 1. / (1. + np.exp(-z))
    raise ValueError(kind)


def event_matrix(train, start):
    matrix = np.vstack([exposure(r["temps"], r["event_index"], start_index(r, start)) for r in train])
    return matrix


def objective_from_accum(accum, records, roughness=0.):
    station_losses = []
    labels = np.array([r["station"] for r in records])
    for site in np.unique(labels):
        vals = accum[labels == site]
        threshold = float(np.mean(vals))
        if not np.isfinite(threshold) or threshold <= 0:
            continue
        station_losses.append(float(np.mean((vals / threshold - 1.) ** 2)))
    return float(np.mean(station_losses)) + roughness


def fit_law(train):
    best = {}

    def consider(model, score):
        kind = model["kind"]
        if kind not in best or score < best[kind]["objective"]:
            best[kind] = {**model, "objective": float(score)}

    for start in STARTS:
        matrix = event_matrix(train, start)
        for base in [-10., -5., 0., 5., 10.]:
            rate = np.maximum(KNOTS - base, 0.)
            model = {"kind": "degree_day", "start": start, "base_c": base}
            score = objective_from_accum(matrix @ rate, train)
            consider(model, score)
        for beta in [.025, .05, .075, .10, .15, .20, .25, .30]:
            rate = np.exp(np.clip(beta * (KNOTS - 10.), -40, 40))
            model = {"kind": "q10_exponential", "start": start, "beta": beta}
            score = objective_from_accum(matrix @ rate, train)
            consider(model, score)
        for midpoint in [-5., 0., 5., 10., 15., 20.]:
            for slope in [.05, .1, .2, .35, .5, .8]:
                rate = 1. / (1. + np.exp(np.clip(-slope * (KNOTS - midpoint), -40, 40)))
                model = {"kind": "sigmoid", "start": start,
                         "midpoint_c": midpoint, "slope": slope}
                score = objective_from_accum(matrix @ rate, train)
                consider(model, score)

        # Monotone piecewise-linear law, normalized to mean rate 1 over knots.
        def loss(rates):
            rough = .01 * float(np.mean(np.diff(rates, n=2) ** 2))
            return objective_from_accum(matrix @ rates, train, rough)

        initial = np.linspace(.25, 1.75, len(KNOTS))
        constraints = [
            {"type": "eq", "fun": lambda r: float(np.mean(r) - 1.)},
            {"type": "ineq", "fun": lambda r: np.diff(r)},
        ]
        fitted = minimize(loss, initial, method="SLSQP", bounds=[(0., 4.)] * len(KNOTS),
                          constraints=constraints, options={"maxiter": 250, "ftol": 1e-10})
        rates = np.maximum.accumulate(np.clip(fitted.x, 0., 4.))
        rates /= rates.mean()
        model = {"kind": "monotone_spline", "start": start, "rates": rates}
        score = loss(rates)
        model["optimizer_success"] = bool(fitted.success)
        consider(model, score)
    return best


def thresholds(model, train):
    by_site = {}
    for r in train:
        begin = start_index(r, model["start"])
        acc = float(np.sum(rate_values(model, r["temps"][begin:r["event_index"] + 1])))
        by_site.setdefault(r["station"], []).append(acc)
    site_thresholds = {site: float(np.mean(values)) for site, values in by_site.items()}
    return site_thresholds, float(np.mean(list(site_thresholds.values())))


def predict(model, record, threshold):
    begin = start_index(record, model["start"])
    temps = record["temps"][begin:]
    cumulative = np.cumsum(rate_values(model, temps))
    crossed = np.flatnonzero(cumulative >= threshold)
    if not len(crossed):
        return NO_CROSSING_DOY
    return float(norm_doy(pd.Timestamp(record["dates"][begin + int(crossed[0])]).to_pydatetime()))


def linear_predict(train, test, include_latitude):
    cols = ["feb_mar_temp"] + (["latitude"] if include_latitude else [])
    x = np.column_stack([np.ones(len(train))] + [np.array([r[c] for r in train]) for c in cols])
    xt = np.column_stack([np.ones(len(test))] + [np.array([r[c] for r in test]) for c in cols])
    beta = np.linalg.lstsq(x, np.array([r["actual_doy"] for r in train]), rcond=None)[0]
    return xt @ beta


def add_scores(scores, preds, validation, split, stage, station, model_name, train, test, pred, selected):
    y = np.array([r["actual_doy"] for r in test])
    error = np.asarray(pred) - y
    scores.append({"validation": validation, "split": split, "bloom_stage": stage,
                   "heldout_station": station, "model": model_name, "n_train": len(train),
                   "n_test": len(test), "test_rmse_days": float(np.sqrt(np.mean(error**2))),
                   "test_mae_days": float(np.mean(np.abs(error))), "test_bias_days": float(np.mean(error)),
                   "selected_start": selected.get("start", ""), "selected_law": selected.get("kind", "linear"),
                   "selected_parameters": str({k:v for k,v in selected.items() if k not in {"rates"}})})
    for r, value in zip(test, pred):
        preds.append({"validation": validation, "split": split, "bloom_stage": stage,
                      "heldout_station": station, "station": r["station"], "year": r["year"],
                      "model": model_name, "actual_doy": r["actual_doy"], "predicted_doy": float(value),
                      "selected_start": selected.get("start", ""), "selected_law": selected.get("kind", "linear")})


def main():
    data = records_by_stage()
    score_rows, prediction_rows, curve_rows = [], [], []
    # Chronological fits pool the response law across stations, then estimate a
    # local threshold from that station's training years.
    for stage, records in data.items():
        for train_end, test_start, test_end in SPLITS:
            train = [r for r in records if r["year"] <= train_end]
            test_by_site = {site: [r for r in records if r["station"] == site and test_start <= r["year"] <= test_end]
                            for site in sorted({r["station"] for r in records})}
            if len(train) < 100:
                continue
            models = fit_law(train)
            # Common empirical baseline, scored on the same held-out records.
            for site, tests in test_by_site.items():
                local_train = [r for r in train if r["station"] == site]
                if len(local_train) < 25 or len(tests) < 8:
                    continue
                linear = linear_predict(local_train, tests, False)
                add_scores(score_rows, prediction_rows, "chronological", f"through_{train_end}",
                           stage, site, "Station Feb-Mar linear", local_train, tests, linear, {})
                for kind, model in models.items():
                    local_thresholds, _ = thresholds(model, train)
                    pred = [predict(model, r, local_thresholds[site]) for r in tests]
                    label = {"degree_day":"Calibrated degree-day", "q10_exponential":"Q10 exponential",
                             "sigmoid":"Sigmoid response", "monotone_spline":"Learned monotone spline"}[kind]
                    add_scores(score_rows, prediction_rows, "chronological", f"through_{train_end}",
                               stage, site, label, train, tests, pred, model)
            for kind, model in models.items():
                for t in np.arange(-20., 31., 1.):
                    curve_rows.append({"validation":"chronological", "split":f"through_{train_end}",
                                       "bloom_stage":stage, "temperature_c":t,
                                       "rate":float(rate_values(model, np.array([t]))[0]),
                                       "law":model["kind"], "start":model["start"],
                                       "objective":model["objective"]})

        # Zero-local-year LOSO: use the mean training-station threshold for a
        # new station and a pooled empirical regression with latitude.
        for heldout in sorted({r["station"] for r in records}):
            train = [r for r in records if r["station"] != heldout]
            test = [r for r in records if r["station"] == heldout]
            if len(train) < 100 or len(test) < 20:
                continue
            models = fit_law(train)
            linear = linear_predict(train, test, True)
            add_scores(score_rows, prediction_rows, "leave_one_station_out", "LOSO", stage,
                       heldout, "Pooled Feb-Mar temperature + latitude", train, test, linear, {})
            for kind, model in models.items():
                _, pooled_threshold = thresholds(model, train)
                pred = [predict(model, r, pooled_threshold) for r in test]
                label = {"degree_day":"Calibrated degree-day", "q10_exponential":"Q10 exponential",
                         "sigmoid":"Sigmoid response", "monotone_spline":"Learned monotone spline"}[kind]
                add_scores(score_rows, prediction_rows, "leave_one_station_out", "LOSO", stage,
                           heldout, label, train, test, pred, model)
                for t in np.arange(-20., 31., 1.):
                    curve_rows.append({"validation":"leave_one_station_out", "split":heldout,
                                       "bloom_stage":stage, "temperature_c":t,
                                       "rate":float(rate_values(model, np.array([t]))[0]),
                                       "law":model["kind"], "start":model["start"],
                                       "objective":model["objective"]})

    scores = pd.DataFrame(score_rows)
    predictions = pd.DataFrame(prediction_rows)
    curves = pd.DataFrame(curve_rows)
    scores.to_csv(SCORES, index=False)
    predictions.to_csv(PREDICTIONS, index=False)
    curves.to_csv(CURVES, index=False)
    print("Median held-out RMSE (days):")
    print(scores.groupby(["validation", "bloom_stage", "model"])["test_rmse_days"].median().round(3).to_string())
    print(f"Saved scores, predictions, and response curves under data/.")


if __name__ == "__main__":
    main()
