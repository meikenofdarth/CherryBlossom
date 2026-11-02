"""Matched 20-station linear baseline for the daily thermal-time work.

Uses JMA daily temperatures and station-years with at least 95% coverage of
the Nov-1-through-May-31 process window. Feb--Mar temperature remains the
empirical comparator used in the previous model work. All coefficients are
fit inside each chronological or leave-one-station-out training fold.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
STATIONS_FILE = ROOT / "data/jma_daily_station_ids.csv"
SCORES = ROOT / "data/daily_thermal_baseline_scores.csv"
PREDICTIONS = ROOT / "data/daily_thermal_baseline_predictions.csv"
MIN_COVERAGE = 0.95
SPLITS = [(1980, 1981, 1994), (1990, 1991, 2005), (2005, 2006, 2024)]


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def make_records() -> dict[tuple[str, str], list[dict]]:
    stations = pd.read_csv(STATIONS_FILE)["Site Name"].tolist()
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce")
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    daily = daily.dropna(subset=["Date", "Temp"])
    by_station = {site: frame.set_index("Date")["Temp"] for site, frame in daily.groupby("Site Name")}

    pheno = pd.read_csv(PHENOLOGY)
    pheno["First_DT"] = pd.to_datetime(pheno["First_DT"], errors="coerce")
    pheno["Full_DT"] = pd.to_datetime(pheno["Full_DT"], errors="coerce")
    pheno["Year"] = pd.to_numeric(pheno["Year"], errors="coerce")
    result = {}
    for site in stations:
        if site not in by_station:
            continue
        site_weather = by_station[site]
        site_rows = pheno[pheno["Site Name"].eq(site)]
        for stage, date_col, doy_col in [
            ("First bloom", "First_DT", "First_DOY"),
            ("Full bloom", "Full_DT", "Full_DOY"),
        ]:
            records = []
            for _, obs in site_rows.iterrows():
                if pd.isna(obs[date_col]) or pd.isna(obs[doy_col]) or pd.isna(obs["Year"]):
                    continue
                year = int(obs["Year"])
                if not 1953 <= year <= 2024:
                    continue
                bloom_date = pd.Timestamp(obs[date_col]).normalize()
                start = pd.Timestamp(year=year - 1, month=11, day=1)
                end = pd.Timestamp(year=year, month=5, day=31)
                season_dates = pd.date_range(start, end, freq="D")
                season_temps = site_weather.reindex(season_dates).to_numpy(dtype=float)
                coverage = float(np.isfinite(season_temps).mean())
                if coverage < MIN_COVERAGE or bloom_date not in season_dates:
                    continue
                feb_mar = (season_dates.year == year) & np.isin(season_dates.month, [2, 3])
                feb_mar_temp = float(np.nanmean(season_temps[feb_mar]))
                if not np.isfinite(feb_mar_temp):
                    continue
                records.append({
                    "station": site,
                    "year": year,
                    "stage": stage,
                    "actual_doy": float(obs[doy_col]),
                    "bloom_date": bloom_date,
                    "feb_mar_temp": feb_mar_temp,
                    "latitude": float(obs["Latitude"]),
                    "coverage": coverage,
                    "species": str(obs.get("Species", "")),
                })
            if records:
                result[(site, stage)] = records
    return result


def fit_predict(train: list[dict], test: list[dict], include_latitude: bool):
    columns = ["feb_mar_temp"] + (["latitude"] if include_latitude else [])
    x_train = np.column_stack([np.ones(len(train))] + [np.array([r[c] for r in train]) for c in columns])
    x_test = np.column_stack([np.ones(len(test))] + [np.array([r[c] for r in test]) for c in columns])
    y_train = np.array([r["actual_doy"] for r in train])
    beta = np.linalg.lstsq(x_train, y_train, rcond=None)[0]
    return x_test @ beta, beta


def record_result(scores, predictions, *, validation, split, model, station, stage, train, test, pred, beta):
    actual = np.array([r["actual_doy"] for r in test])
    errors = pred - actual
    scores.append({
        "validation": validation,
        "split": split,
        "heldout_station": station,
        "bloom_stage": stage,
        "model": model,
        "n_train": len(train),
        "n_test": len(test),
        "test_start_year": min(r["year"] for r in test),
        "test_end_year": max(r["year"] for r in test),
        "test_rmse_days": rmse(actual, pred),
        "test_mae_days": float(np.mean(np.abs(errors))),
        "test_bias_days": float(np.mean(errors)),
        "mean_season_coverage": float(np.mean([r["coverage"] for r in test])),
        "temperature_slope": float(beta[1]),
        "latitude_slope": float(beta[2]) if len(beta) > 2 else np.nan,
    })
    for obs, value in zip(test, pred):
        predictions.append({
            "validation": validation,
            "split": split,
            "heldout_station": station,
            "bloom_stage": stage,
            "model": model,
            "station": obs["station"],
            "year": obs["year"],
            "actual_doy": obs["actual_doy"],
            "predicted_doy": float(value),
            "feb_mar_temp": obs["feb_mar_temp"],
            "season_coverage": obs["coverage"],
        })


def main() -> None:
    by = make_records()
    score_rows, prediction_rows = [], []
    # Chronological evaluation: each station's linear baseline is calibrated
    # from its own past observations only.
    for (station, stage), records in by.items():
        for train_end, test_start, test_end in SPLITS:
            train = [r for r in records if r["year"] <= train_end]
            test = [r for r in records if test_start <= r["year"] <= test_end]
            if len(train) < 25 or len(test) < 8:
                continue
            pred, beta = fit_predict(train, test, include_latitude=False)
            record_result(score_rows, prediction_rows, validation="chronological",
                          split=f"through_{train_end}", model="Station Feb-Mar temperature",
                          station=station, stage=stage, train=train, test=test, pred=pred, beta=beta)

    # Zero-local-year LOSO comparator: pooled Feb--Mar temperature plus
    # latitude, using the other stations' data only.
    for (heldout, stage), test in by.items():
        train = [r for (site, candidate_stage), rows in by.items()
                 if site != heldout and candidate_stage == stage for r in rows]
        if len(train) < 40 or len(test) < 8:
            continue
        pred, beta = fit_predict(train, test, include_latitude=True)
        record_result(score_rows, prediction_rows, validation="leave_one_station_out",
                      split="LOSO", model="Pooled Feb-Mar temperature + latitude",
                      station=heldout, stage=stage, train=train, test=test, pred=pred, beta=beta)

    scores = pd.DataFrame(score_rows)
    predictions = pd.DataFrame(prediction_rows)
    scores.to_csv(SCORES, index=False)
    predictions.to_csv(PREDICTIONS, index=False)
    print("Eligible matched station-year samples:")
    for (station, stage), rows in by.items():
        print(f"  {station:12s} {stage:11s} n={len(rows):2d} years={min(r['year'] for r in rows)}-{max(r['year'] for r in rows)}")
    print("\nMedian held-out RMSE (days):")
    print(scores.groupby(["validation", "bloom_stage", "model"])["test_rmse_days"].median().round(3).to_string())
    print(f"\nWrote {SCORES.relative_to(ROOT)} and {PREDICTIONS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
