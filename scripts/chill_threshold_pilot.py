"""Chill-threshold pilot on the 20 JMA weather stations.

Implements docs/chill_threshold_study_plan.md (pre-specified 2026-12-03):
winter temperature Tw (Dec-Jan mean), chill days CD (Nov-Feb days with mean
0-7.2 C), forcing F (30-day mean ending at the station's training mean bloom
day), models M0-M3, switch-point estimates S1/S2 and validations V1/V2.

Outputs (data/): chill_pilot_station_seasons.csv, chill_pilot_scores.csv,
chill_pilot_station_slopes.csv, chill_pilot_switch.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RNG = np.random.default_rng(20261203)
N_BOOT = 2000
THETA_GRID = np.arange(4.0, 10.0001, 0.25)
MIN_SEASONS = 20
COVERAGE = 0.9
WARM_STATION_TW = 7.0
COLD_STATION_TW = 3.0


# ----------------------------------------------------------------- data
def load_daily():
    d = pd.read_csv(DATA / "jma_daily_nov_may_available.csv", usecols=["Site Name", "Date", "Temp"],
                    parse_dates=["Date"])
    d = d.dropna(subset=["Temp"]).drop_duplicates(["Site Name", "Date"])
    d["season"] = np.where(d.Date.dt.month >= 11, d.Date.dt.year + 1, d.Date.dt.year)
    return d


def load_bloom(stage):
    col_dt = "First_DT" if stage == "first" else "Full_DT"
    tax_col = "First_Bloom_Assigned_Target_Taxon" if stage == "first" else "Full_Bloom_Assigned_Target_Taxon"
    p = pd.read_csv(DATA / "station_year_phenology.csv", usecols=["Site Name", "Year", col_dt, "Latitude"])
    a = pd.read_csv(DATA / "station_year_species_audit.csv", encoding="utf-8-sig",
                    usecols=["Site Name", "Year", tax_col])
    b = p.merge(a, on=["Site Name", "Year"], how="left").dropna(subset=[col_dt])
    b["bloom_date"] = pd.to_datetime(b[col_dt])
    b["D"] = b.bloom_date.dt.dayofyear.astype(float)
    b["taxon"] = b[tax_col].fillna("unknown")
    return b.rename(columns={"Year": "season"})[["Site Name", "season", "bloom_date", "D", "taxon", "Latitude"]]


def season_series(daily):
    """Per station-season daily temperature series indexed by date (small gaps interpolated)."""
    out = {}
    for (st, s), g in daily.groupby(["Site Name", "season"]):
        idx = pd.date_range(f"{s - 1}-11-01", f"{s}-05-31")
        t = g.set_index("Date").Temp.reindex(idx)
        out[(st, s)] = t
    return out


def window_mean(t, start, end):
    w = t.loc[start:end]
    n_days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
    return w.mean() if w.notna().sum() >= COVERAGE * n_days else np.nan


def season_features(series, st, s, tw_start_month=12):
    t = series[(st, s)]
    tw_start = f"{s - 1}-{tw_start_month:02d}-01"
    tw = window_mean(t, tw_start, f"{s}-01-31")
    cw = t.loc[f"{s - 1}-11-01":f"{s}-02-28"]
    cd = float(((cw >= 0) & (cw <= 7.2)).sum()) if cw.notna().sum() >= COVERAGE * len(cw) else np.nan
    spring = t.loc[f"{s}-02-01":f"{s}-05-31"]
    ok_spring = spring.notna().sum() >= COVERAGE * len(spring)
    return tw, cd, ok_spring


def forcing(series, st, s, mean_doy):
    t = series[(st, s)]
    end = pd.Timestamp(f"{s}-01-01") + pd.Timedelta(days=int(round(mean_doy)) - 1)
    return window_mean(t, end - pd.Timedelta(days=29), end)


def gdd_path(series, st, s):
    t = series[(st, s)].loc[f"{s}-02-01":f"{s}-05-31"].interpolate(limit=3, limit_direction="both")
    return np.cumsum(np.clip(t.to_numpy() - 5.0, 0, None)), t.index


def build_panel(stage, tw_start_month=12):
    daily = load_daily()
    series = season_series(daily)
    bloom = load_bloom(stage)
    bloom = bloom[bloom.taxon.str.startswith("Somei")]
    rows = []
    for r in bloom.itertuples(index=False):
        key = (r[0], r.season)
        if key not in series:
            continue
        tw, cd, ok = season_features(series, r[0], r.season, tw_start_month)
        if np.isnan(tw) or np.isnan(cd) or not ok:
            continue
        g, idx = gdd_path(series, r[0], r.season)
        pos = np.searchsorted(idx, r.bloom_date)
        if pos >= len(g) or idx[0] > r.bloom_date:
            continue
        rows.append({"station": r[0], "season": r.season, "D": r.D, "Tw": tw, "CD": cd,
                     "gdd_at_bloom": g[pos], "Latitude": r.Latitude})
    panel = pd.DataFrame(rows)
    n = panel.groupby("station").size()
    panel = panel[panel.station.isin(n[n >= MIN_SEASONS].index)].reset_index(drop=True)
    return panel, series


# --------------------------------------------------------------- models
def add_forcing(df, series, mean_doy):
    df = df.copy()
    df["F"] = [forcing(series, st, s, mean_doy[st]) for st, s in zip(df.station, df.season)]
    return df


def design(df, kind, theta=None, year=False, stations=None):
    stations = stations if stations is not None else sorted(df.station.unique())
    X = [(df.station == s).astype(float).to_numpy() for s in stations]
    X.append(df.F.to_numpy())
    if kind in ("M1", "M2"):
        X.append(df.Tw.to_numpy())
    if kind == "M2":
        X.append(np.maximum(0, df.Tw.to_numpy() - theta))
    if year:
        X.append((df.season.to_numpy() - 1990) / 10)
    return np.column_stack(X)


def fit_linear(train, kind, year=False):
    stations = sorted(train.station.unique())
    y = train.D.to_numpy()
    if kind != "M2":
        X = design(train, kind, year=year, stations=stations)
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        return {"kind": kind, "b": b, "theta": None, "stations": stations, "year": year}
    best = None
    for th in THETA_GRID:
        X = design(train, kind, th, year, stations)
        b, res, *_ = np.linalg.lstsq(X, y, rcond=None)
        sse = float(np.sum((y - X @ b) ** 2))
        if best is None or sse < best[0]:
            best = (sse, th, b)
    return {"kind": kind, "b": best[2], "theta": best[1], "stations": stations, "year": year}


def predict_linear(fit, test):
    X = design(test, fit["kind"], fit["theta"], fit["year"], fit["stations"])
    return X @ fit["b"]


def fit_m3(train):
    stations = sorted(train.station.unique())
    X = np.column_stack([(train.station == s).astype(float) for s in stations] + [train.CD.to_numpy()])
    b = np.linalg.lstsq(X, np.log(train.gdd_at_bloom.clip(lower=1)), rcond=None)[0]
    return {"logk": dict(zip(stations, b[:-1])), "c": -b[-1]}


def predict_m3(fit, test, series):
    out = []
    for r in test.itertuples(index=False):
        R = np.exp(fit["logk"][r.station] - fit["c"] * r.CD)
        g, idx = gdd_path(series, r.station, r.season)
        pos = int(np.searchsorted(g, R))
        pos = min(pos, len(g) - 1)
        out.append(float(idx[pos].dayofyear))
    return np.array(out)


# ----------------------------------------------------------- validation
def split_masks(panel, how):
    if how == "warm20":
        q = panel.groupby("station").Tw.transform(lambda s: s.quantile(0.8))
        return panel.Tw >= q
    if how == "cold20":
        q = panel.groupby("station").Tw.transform(lambda s: s.quantile(0.2))
        return panel.Tw <= q
    if how == "chrono1995":
        return panel.season > 1995
    raise ValueError(how)


def run_validation(panel, series, variant, stage, year=False):
    rows = []
    for how in ("warm20", "cold20", "chrono1995"):
        test_mask = split_masks(panel, how)
        train, test = panel[~test_mask], panel[test_mask]
        test = test[test.station.isin(train.station.unique())]  # units with no training seasons
        mean_doy = train.groupby("station").D.mean()
        train, test = add_forcing(train, series, mean_doy), add_forcing(test, series, mean_doy)
        train, test = train.dropna(subset=["F"]), test.dropna(subset=["F"])
        test = test[test.station.isin(train.station.unique())]
        preds = {}
        for kind in ("M0", "M1", "M2"):
            f = fit_linear(train, kind, year)
            preds[kind] = (predict_linear(f, test), f)
        f3 = fit_m3(train)
        preds["M3"] = (predict_m3(f3, test, series), f3)
        for kind, (p, f) in preds.items():
            tt = test.assign(pred=p)
            for st, g in tt.groupby("station"):
                err = g.pred - g.D
                sst = np.sum((g.D - g.D.mean()) ** 2)
                rows.append({"stage": stage, "variant": variant, "split": how, "model": kind,
                             "station": st, "n_test": len(g),
                             "rmse": float(np.sqrt(np.mean(err ** 2))), "bias": float(err.mean()),
                             "pred_r2": float(1 - np.sum(err ** 2) / sst) if sst > 0 else np.nan,
                             "theta": f.get("theta") if isinstance(f, dict) else None,
                             "m3_c": f.get("c") if kind == "M3" else None})
    return pd.DataFrame(rows)


# --------------------------------------------------------- switch points
def station_slopes(panel, series, year=False):
    mean_doy = panel.groupby("station").D.mean()
    df = add_forcing(panel, series, mean_doy).dropna(subset=["F"])
    rows = []
    for st, g in df.groupby("station"):
        cols = [np.ones(len(g)), g.F, g.Tw] + ([(g.season - 1990) / 10] if year else [])
        X = np.column_stack(cols)
        b, *_ = np.linalg.lstsq(X, g.D, rcond=None)
        resid = g.D - X @ b
        s2 = np.sum(resid ** 2) / (len(g) - X.shape[1])
        se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
        rows.append({"station": st, "n": len(g), "mean_Tw": g.Tw.mean(), "latitude": g.Latitude.iloc[0],
                     "beta_F": b[1], "beta_W": b[2], "se_W": se[2]})
    return pd.DataFrame(rows), df


def s1_crossing(sl):
    w = 1 / sl.se_W ** 2
    X = np.column_stack([np.ones(len(sl)), sl.mean_Tw])
    W = np.diag(w)
    b = np.linalg.solve(X.T @ W @ X, X.T @ W @ sl.beta_W)
    return (-b[0] / b[1] if b[1] > 0 else np.nan), b


def s2_hinge(df, year=False):
    f = fit_linear(df, "M2", year)
    b1, b2 = f["b"][-2 - int(year)], f["b"][-1 - int(year)]
    switch = f["theta"] if (b1 <= 0 < b1 + b2) else np.nan
    return switch, f["theta"], b1, b2


def switch_points(panel, series, stage, variant, year=False):
    sl, df = station_slopes(panel, series, year)
    x1, b = s1_crossing(sl)
    x2, th, b1, b2 = s2_hinge(df, year)
    st = sl.station.to_numpy()
    boot1, boot2 = [], []
    for _ in range(N_BOOT):
        pick = RNG.choice(st, len(st), replace=True)
        bs = pd.concat([sl[sl.station == s] for s in pick])
        boot1.append(s1_crossing(bs)[0])
        parts = []
        for i, s in enumerate(pick):
            parts.append(df[df.station == s].assign(station=f"{s}#{i}"))
        boot2.append(s2_hinge(pd.concat(parts), year)[0])
    boot1, boot2 = np.array(boot1), np.array(boot2)
    sl["stage"], sl["variant"] = stage, variant
    res = [{"stage": stage, "variant": variant, "estimate": "S1 spatial crossing",
            "value_c": x1, "ci_low": np.nanpercentile(boot1, 2.5), "ci_high": np.nanpercentile(boot1, 97.5),
            "share_boot_defined": float(np.mean(~np.isnan(boot1))),
            "detail": f"beta_W = {b[0]:.3f} + {b[1]:.3f} * meanTw"},
           {"stage": stage, "variant": variant, "estimate": "S2 pooled hinge",
            "value_c": x2, "ci_low": np.nanpercentile(boot2, 2.5) if np.any(~np.isnan(boot2)) else np.nan,
            "ci_high": np.nanpercentile(boot2, 97.5) if np.any(~np.isnan(boot2)) else np.nan,
            "share_boot_defined": float(np.mean(~np.isnan(boot2))),
            "detail": f"theta={th:.2f}, slope below={b1:.3f}, above={b1 + b2:.3f} d/C"}]
    return pd.DataFrame(res), sl


def main():
    scores, slopes, switches, panels = [], [], [], []
    variants = [("first", "primary", 12, False), ("full", "primary", 12, False),
                ("first", "year_term", 12, True), ("first", "Tw_Nov_Jan", 11, False)]
    for stage, variant, twm, year in variants:
        panel, series = build_panel(stage, twm)
        panels.append(panel.assign(stage=stage, variant=variant))
        print(f"{stage}/{variant}: {panel.station.nunique()} stations, {len(panel)} seasons")
        scores.append(run_validation(panel, series, variant, stage, year))
        sw, sl = switch_points(panel, series, stage, variant, year)
        switches.append(sw)
        slopes.append(sl)
        print(sw[["estimate", "value_c", "ci_low", "ci_high", "share_boot_defined", "detail"]].round(3).to_string())
    pd.concat(panels).to_csv(DATA / "chill_pilot_station_seasons.csv", index=False, float_format="%.5g")
    sc = pd.concat(scores)
    sc.to_csv(DATA / "chill_pilot_scores.csv", index=False, float_format="%.5g")
    pd.concat(slopes).to_csv(DATA / "chill_pilot_station_slopes.csv", index=False, float_format="%.5g")
    pd.concat(switches).to_csv(DATA / "chill_pilot_switch.csv", index=False, float_format="%.5g")


if __name__ == "__main__":
    main()
