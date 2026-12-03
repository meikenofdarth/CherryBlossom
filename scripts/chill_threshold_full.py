"""Chill-threshold study on the full Somei-yoshino network.

Same analysis as scripts/chill_threshold_pilot.py (functions imported unchanged),
on all stations with JMA daily weather: the 20 pilot weather stations plus the
64 bulk-downloaded ones (data/jma_daily_full_network_obsdl.csv, quality 8 only).
Rules: docs/chill_threshold_study_plan.md, "Full-network run" section.

Variants: first/primary, full/primary, first/year_term, first/Tw_Nov_Jan (as in
the pilot), and first/homog, full/homog (stations split at homogeneity breaks).

The pooled-hinge bootstrap (S2) is computed with station intercepts profiled out
(within-unit demeaning; identical least squares by Frisch-Waugh-Lovell) so 2,000
resamples of ~80 stations run in seconds. `--check-pilot` confirms it reproduces
data/chill_pilot_switch.csv exactly on the pilot data.

Outputs (data/): chill_full_station_seasons.csv, chill_full_scores.csv,
chill_full_station_slopes.csv, chill_full_switch.csv, chill_full_summary.csv,
chill_full_breaks.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402

DATA = ROOT / "data"
PREFIX = "chill_full"


# ----------------------------------------------------------------- data
def load_daily_full():
    a = pd.read_csv(DATA / "jma_daily_nov_may_available.csv", usecols=["Site Name", "Date", "Temp"],
                    parse_dates=["Date"])
    b = pd.read_csv(DATA / "jma_daily_full_network_obsdl.csv", usecols=["Site Name", "Date", "Temp", "Quality"],
                    parse_dates=["Date"])
    b = b[b.Quality == 8].drop(columns="Quality")
    assert not set(a["Site Name"]) & set(b["Site Name"])
    d = pd.concat([a, b]).dropna(subset=["Temp"]).drop_duplicates(["Site Name", "Date"])
    d["season"] = np.where(d.Date.dt.month >= 11, d.Date.dt.year + 1, d.Date.dt.year)
    return d


def homogeneity_breaks():
    """Break dates per station: obsdl homogeneity changes; status-3 relocations for pilot stations."""
    o = pd.read_csv(DATA / "jma_daily_full_network_obsdl.csv", usecols=["Site Name", "Date", "Homogeneity"],
                    parse_dates=["Date"]).dropna().sort_values(["Site Name", "Date"])
    o = o[o.groupby("Site Name").Homogeneity.diff() > 0]
    rows = [{"station": s, "break_date": d, "source": "obsdl homogeneity number"}
            for s, d in zip(o["Site Name"], o.Date)]
    m = pd.read_csv(DATA / "jma_weather_station_move_events.csv", parse_dates=["event_date"])
    m = m[m.mean_temp_status_code == 3]
    rows += [{"station": s, "break_date": d, "source": "JMA move event, status 3"}
             for s, d in zip(m.station, m.event_date)]
    return pd.DataFrame(rows)


def split_at_breaks(panel, series, breaks):
    """Relabel each station-season by homogeneity segment; drop seasons whose window holds a break."""
    keep, labels = [], []
    for r in panel.itertuples():
        bd = breaks.loc[breaks.station == r.station, "break_date"]
        start, end = pd.Timestamp(f"{r.season - 1}-11-01"), pd.Timestamp(f"{r.season}-05-31")
        inside = ((bd > start) & (bd <= end)).any()  # a break on 1 Nov starts the season cleanly
        keep.append(not inside)
        labels.append(f"{r.station}|{int((bd <= start).sum())}")
    p = panel.assign(unit=labels)[keep]
    n = p.groupby("unit").size()
    p = p[p.unit.isin(n[n >= cp.MIN_SEASONS].index)].copy()
    new_series = {(u, s): series[(st, s)] for u, st, s in zip(p.unit, p.station, p.season)}
    p["site"] = p.station
    p["station"] = p.unit
    return p.drop(columns="unit").reset_index(drop=True), new_series


# ------------------------------------------------------- fast pooled hinge
def hinge_crossproducts(df, year):
    """Per station and theta: X'X, X'y, y'y of within-station demeaned [F, Tw, hinge(, year)]."""
    out = {}
    for st, g in df.groupby("station"):
        y = g.D.to_numpy() - g.D.mean()
        base = [g.F.to_numpy(), g.Tw.to_numpy()] + ([(g.season.to_numpy() - 1990) / 10] if year else [])
        mats = []
        for th in cp.THETA_GRID:
            cols = base[:2] + [np.maximum(0, g.Tw.to_numpy() - th)] + base[2:]
            X = np.column_stack(cols)
            X = X - X.mean(axis=0)
            mats.append((X.T @ X, X.T @ y, y @ y))
        out[st] = mats
    return out


def hinge_from_crossproducts(cps, picks):
    best = None
    for k, th in enumerate(cp.THETA_GRID):
        XtX = sum(cps[s][k][0] for s in picks)
        Xty = sum(cps[s][k][1] for s in picks)
        yty = sum(cps[s][k][2] for s in picks)
        b = np.linalg.lstsq(XtX, Xty, rcond=None)[0]
        sse = yty - 2 * b @ Xty + b @ XtX @ b
        if best is None or sse < best[0] - 1e-9:
            best = (sse, th, b)
    _, th, b = best
    b1, b2 = b[1], b[2]
    return (th if b1 <= 0 < b1 + b2 else np.nan), th, b1, b2


def switch_points_fast(panel, series, stage, variant, year=False):
    sl, df = cp.station_slopes(panel, series, year)
    x1, b = cp.s1_crossing(sl)
    cps = hinge_crossproducts(df, year)
    st = sl.station.to_numpy()
    x2, th, b1, b2 = hinge_from_crossproducts(cps, st)
    boot1, boot2 = [], []
    for _ in range(cp.N_BOOT):
        pick = cp.RNG.choice(st, len(st), replace=True)
        bs = sl.set_index("station").loc[pick].reset_index()
        boot1.append(cp.s1_crossing(bs)[0])
        boot2.append(hinge_from_crossproducts(cps, pick)[0])
    boot1, boot2 = np.array(boot1), np.array(boot2)
    sl["stage"], sl["variant"] = stage, variant
    ok2 = np.any(~np.isnan(boot2))
    res = [{"stage": stage, "variant": variant, "estimate": "S1 spatial crossing",
            "value_c": x1, "ci_low": np.nanpercentile(boot1, 2.5), "ci_high": np.nanpercentile(boot1, 97.5),
            "share_boot_defined": float(np.mean(~np.isnan(boot1))),
            "detail": f"beta_W = {b[0]:.3f} + {b[1]:.3f} * meanTw"},
           {"stage": stage, "variant": variant, "estimate": "S2 pooled hinge",
            "value_c": x2, "ci_low": np.nanpercentile(boot2, 2.5) if ok2 else np.nan,
            "ci_high": np.nanpercentile(boot2, 97.5) if ok2 else np.nan,
            "share_boot_defined": float(np.mean(~np.isnan(boot2))),
            "detail": f"theta={th:.2f}, slope below={b1:.3f}, above={b1 + b2:.3f} d/C"}]
    return pd.DataFrame(res), sl


# ------------------------------------------------------------- summary
def summarise(scores, panels, seed=20261203, n_boot=2000):
    """Median paired (model - M0) RMSE per group, station-bootstrap 95% interval, wins."""
    rng = np.random.default_rng(seed)
    rows = []
    for (stage, variant), sc in scores.groupby(["stage", "variant"]):
        p = panels[(panels.stage == stage) & (panels.variant == variant)]
        mtw = p.groupby("station").Tw.mean()
        grp = pd.Series(np.where(mtw >= cp.WARM_STATION_TW, "warm",
                                 np.where(mtw < cp.COLD_STATION_TW, "cold", "mid")), index=mtw.index)
        for split, s in sc.groupby("split"):
            w = s.pivot_table(index="station", columns="model", values="rmse")
            for model in ("M1", "M2", "M3"):
                diff = (w[model] - w.M0).dropna()
                for g in ("all", "warm", "cold"):
                    d = diff if g == "all" else diff[grp.reindex(diff.index) == g]
                    if len(d) == 0:
                        continue
                    boots = [np.median(rng.choice(d.to_numpy(), len(d))) for _ in range(n_boot)]
                    rows.append({"stage": stage, "variant": variant, "split": split, "model": model,
                                 "group": g, "n": len(d), "M0": w.M0.reindex(d.index).median(),
                                 "model_rmse": w[model].reindex(d.index).median(),
                                 "med_diff": float(np.median(d)), "lo": np.percentile(boots, 2.5),
                                 "hi": np.percentile(boots, 97.5), "wins": int((d < 0).sum())})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- main
VARIANTS = [("first", "primary", 12, False, False), ("full", "primary", 12, False, False),
            ("first", "year_term", 12, True, False), ("first", "Tw_Nov_Jan", 11, False, False),
            ("first", "homog", 12, False, True), ("full", "homog", 12, False, True)]


def check_pilot():
    """Fast S2 on the pilot data must reproduce data/chill_pilot_switch.csv."""
    old = pd.read_csv(DATA / "chill_pilot_switch.csv")
    new = []
    for stage, variant, twm, year, _ in VARIANTS[:4]:
        panel, series = cp.build_panel(stage, twm)
        new.append(switch_points_fast(panel, series, stage, variant, year)[0])
    new = pd.concat(new).reset_index(drop=True)
    cols = ["value_c", "ci_low", "ci_high", "share_boot_defined"]
    diff = (old[cols] - new[cols]).abs().max().max()
    print(new[["stage", "variant", "estimate"] + cols + ["detail"]].round(4).to_string())
    print(f"max abs difference vs pilot: {diff:.2e}; details equal: {(old.detail == new.detail).all()}")


def main():
    cp.load_daily = load_daily_full
    breaks = homogeneity_breaks()
    breaks.to_csv(DATA / f"{PREFIX}_breaks.csv", index=False, date_format="%Y-%m-%d")
    scores, slopes, switches, panels = [], [], [], []
    cache = {}
    for stage, variant, twm, year, homog in VARIANTS:
        if (stage, twm) not in cache:
            cache[(stage, twm)] = cp.build_panel(stage, twm)
        panel, series = cache[(stage, twm)]
        if homog:
            panel, series = split_at_breaks(panel, series, breaks)
        panels.append(panel.assign(stage=stage, variant=variant))
        print(f"{stage}/{variant}: {panel.station.nunique()} units, {len(panel)} seasons", flush=True)
        scores.append(cp.run_validation(panel, series, variant, stage, year))
        sw, sl = switch_points_fast(panel, series, stage, variant, year)
        switches.append(sw)
        slopes.append(sl)
        print(sw[["estimate", "value_c", "ci_low", "ci_high", "share_boot_defined", "detail"]].round(3).to_string(),
              flush=True)
    pan = pd.concat(panels)
    pan.to_csv(DATA / f"{PREFIX}_station_seasons.csv", index=False, float_format="%.5g")
    sc = pd.concat(scores)
    sc.to_csv(DATA / f"{PREFIX}_scores.csv", index=False, float_format="%.5g")
    pd.concat(slopes).to_csv(DATA / f"{PREFIX}_station_slopes.csv", index=False, float_format="%.5g")
    pd.concat(switches).to_csv(DATA / f"{PREFIX}_switch.csv", index=False, float_format="%.5g")
    sm = summarise(sc, pan)
    sm.to_csv(DATA / f"{PREFIX}_summary.csv", index=False, float_format="%.4g")
    print(sm[sm.group != "all"].round(2).to_string(index=False))


if __name__ == "__main__":
    check_pilot() if "--check-pilot" in sys.argv else main()
