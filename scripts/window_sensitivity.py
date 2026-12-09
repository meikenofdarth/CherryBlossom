"""H68: temperature sensitivity of bloom in 5-year pieces (4- and 6-year checks).

Declared in docs/research_log.md (H68) before running.

Per piece (non-overlapping window) and station group (warm Tw >= 7 C, cold < 3 C,
middle), pooled within-window regression with station intercepts:
  M_F : D ~ F                      -> beta_F, days per C of spring (30-day) warmth
  M_FW: D ~ F + Tw + max(0, Tw - theta), theta = 7.5 (first) / 7.0 (full)
A station enters a piece with >= 3 seasons in it. Trend of beta across pieces:
WLS on piece mid-year (weight = 1/relative variance of beta), per decade.
CIs: 2,000 station-cluster bootstraps of the whole analysis.

Added after the declared result: a 5-year version with F re-centred on each
station's mean bloom DOY within each piece (f_window = piece_mean), because a
fixed window drifts relative to bloom as bloom advances; and the hinge column is
dropped from M_FW when no season in a piece exceeds theta.

Outputs (data/): window_sensitivity_pieces.csv, window_sensitivity_trends.csv,
window_sensitivity_sliding.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402
import chill_threshold_full as cf  # noqa: E402

DATA = ROOT / "data"
SEED = 20261212
N_BOOT = 2000
START, END = 1953, 2022
MIN_IN_PIECE = 3
THETA = {"first": 7.5, "full": 7.0}
GROUPS = ("warm", "middle", "cold")


def windows(length, step=None):
    step = step or length
    return [(a, a + length - 1) for a in range(START, END - length + 2, step)]


def panel(stage):
    p, series = cp.build_panel(stage, 12)
    df = cp.add_forcing(p, series, p.groupby("station").D.mean()).dropna(subset=["F"])
    mt = df.groupby("station").Tw.mean()
    df["group"] = df.station.map(lambda s: "warm" if mt[s] >= cp.WARM_STATION_TW
                                 else "cold" if mt[s] < cp.COLD_STATION_TW else "middle")
    df["H"] = np.maximum(0, df.Tw - THETA[stage])
    return df, series


def piece_centred(df, series, wins, stage):
    """Added after the declared result: F re-centred on each station's mean bloom DOY within each piece."""
    out = []
    for a, b in wins:
        d = df[df.season.between(a, b)].copy()
        md = d.groupby("station").D.mean()
        d["F"] = [cp.forcing(series, st, s, md[st]) for st, s in zip(d.station, d.season)]
        out.append(d)
    o = pd.concat(out).dropna(subset=["F"])
    o["H"] = np.maximum(0, o.Tw - THETA[stage])
    return o


def contributions(df, wins):
    """Per (window, station): within-station-window demeaned X'X and X'y for [F, Tw, H]."""
    out = {}
    for k, (a, b) in enumerate(wins):
        d = df[df.season.between(a, b)]
        for st, g in d.groupby("station"):
            if len(g) < MIN_IN_PIECE:
                continue
            X = g[["F", "Tw", "H"]].to_numpy(float)
            X = X - X.mean(axis=0)
            y = g.D.to_numpy(float) - g.D.mean()
            out[(k, st)] = (X.T @ X, X.T @ y, len(g))
    return out


def piece_betas(con, wins, members, mult):
    """beta and weight per window for M_F and M_FW, given station multiplicities."""
    res = {}
    for k in range(len(wins)):
        XtX, Xty, n, ns = np.zeros((3, 3)), np.zeros(3), 0, 0
        for st in members:
            c = con.get((k, st))
            if c is None or mult.get(st, 0) == 0:
                continue
            m = mult[st]
            XtX += m * c[0]
            Xty += m * c[1]
            n += m * c[2]
            ns += m
        if ns < 3 or XtX[0, 0] <= 0:
            res[k] = (np.nan, 0.0, np.nan, 0.0, n, ns)
            continue
        bF = Xty[0] / XtX[0, 0]
        keep = [0, 1, 2] if XtX[2, 2] > 1e-9 else [0, 1]  # no season above theta: hinge column is all zero
        try:
            inv = np.linalg.inv(XtX[np.ix_(keep, keep)])
            bFW = (inv @ Xty[keep])[0]
            wFW = 1 / inv[0, 0]
        except np.linalg.LinAlgError:
            bFW, wFW = np.nan, 0.0
        res[k] = (bF, XtX[0, 0], bFW, wFW, n, ns)
    return res


def wls_trend(mid, beta, w):
    ok = np.isfinite(beta) & (w > 0)
    if ok.sum() < 3:
        return np.nan
    x, y, w = mid[ok] / 10, beta[ok], w[ok]
    xm, ym = np.average(x, weights=w), np.average(y, weights=w)
    return float(np.sum(w * (x - xm) * (y - ym)) / np.sum(w * (x - xm) ** 2))


def analyse(df, stage, length, rng):
    wins = windows(length)
    mid = np.array([(a + b) / 2 for a, b in wins])
    con = contributions(df, wins)
    stations = {g: sorted(df[df.group == g].station.unique()) for g in GROUPS}

    def run(mults):
        out = {}
        for g in GROUPS:
            r = piece_betas(con, wins, stations[g], mults[g])
            bF = np.array([r[k][0] for k in range(len(wins))])
            wF = np.array([r[k][1] for k in range(len(wins))])
            bFW = np.array([r[k][2] for k in range(len(wins))])
            wFW = np.array([r[k][3] for k in range(len(wins))])
            out[g] = {"bF": bF, "bFW": bFW, "trend_F": wls_trend(mid, bF, wF),
                      "trend_FW": wls_trend(mid, bFW, wFW), "r": r}
        return out

    point = run({g: {s: 1 for s in stations[g]} for g in GROUPS})
    boots = []
    for _ in range(N_BOOT):
        mults = {}
        for g in GROUPS:
            pick = rng.choice(stations[g], len(stations[g]), replace=True)
            u, c = np.unique(pick, return_counts=True)
            mults[g] = dict(zip(u, c))
        boots.append(run(mults))

    pieces, trends = [], []
    for g in GROUPS:
        for k, (a, b) in enumerate(wins):
            bsF = np.array([bt[g]["bF"][k] for bt in boots])
            bsFW = np.array([bt[g]["bFW"][k] for bt in boots])
            r = point[g]["r"][k]
            pieces.append({"stage": stage, "length": length, "start": a, "end": b, "mid": mid[k], "group": g,
                           "n_stations": r[5], "n_seasons": r[4],
                           "beta_F": point[g]["bF"][k], "beta_F_lo": np.nanpercentile(bsF, 2.5),
                           "beta_F_hi": np.nanpercentile(bsF, 97.5),
                           "beta_F_with_winter": point[g]["bFW"][k], "beta_FW_lo": np.nanpercentile(bsFW, 2.5),
                           "beta_FW_hi": np.nanpercentile(bsFW, 97.5)})
        for model in ("F", "FW"):
            bs = np.array([bt[g][f"trend_{model}"] for bt in boots])
            trends.append({"stage": stage, "length": length, "group": g, "model": model,
                           "trend_per_decade": point[g][f"trend_{model}"],
                           "ci_low": np.nanpercentile(bs, 2.5), "ci_high": np.nanpercentile(bs, 97.5)})
    for model in ("F", "FW"):
        bs = np.array([bt["warm"][f"trend_{model}"] - bt["cold"][f"trend_{model}"] for bt in boots])
        trends.append({"stage": stage, "length": length, "group": "warm_minus_cold", "model": model,
                       "trend_per_decade": point["warm"][f"trend_{model}"] - point["cold"][f"trend_{model}"],
                       "ci_low": np.nanpercentile(bs, 2.5), "ci_high": np.nanpercentile(bs, 97.5)})
    return pd.DataFrame(pieces), pd.DataFrame(trends)


def sliding(df, stage):
    wins = windows(5, step=1)
    con = contributions(df, wins)
    rows = []
    for g in GROUPS:
        st = sorted(df[df.group == g].station.unique())
        r = piece_betas(con, wins, st, {s: 1 for s in st})
        for k, (a, b) in enumerate(wins):
            rows.append({"stage": stage, "start": a, "end": b, "mid": (a + b) / 2, "group": g,
                         "beta_F": r[k][0], "beta_F_with_winter": r[k][2]})
    return pd.DataFrame(rows)


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    P, T, S = [], [], []
    for stage in ("first", "full"):
        df, series = panel(stage)
        print(f"{stage}: {df.station.nunique()} stations; groups "
              f"{df.groupby('group').station.nunique().to_dict()}", flush=True)
        for length in (5, 4, 6):
            p, t = analyse(df, stage, length, rng)
            P.append(p.assign(f_window="station_mean")), T.append(t.assign(f_window="station_mean"))
        p, t = analyse(piece_centred(df, series, windows(5), stage), stage, 5, rng)
        P.append(p.assign(f_window="piece_mean")), T.append(t.assign(f_window="piece_mean"))
        S.append(sliding(df, stage))
    pieces, trends = pd.concat(P), pd.concat(T)
    pieces.to_csv(DATA / "window_sensitivity_pieces.csv", index=False, float_format="%.4g")
    trends.to_csv(DATA / "window_sensitivity_trends.csv", index=False, float_format="%.4g")
    pd.concat(S).to_csv(DATA / "window_sensitivity_sliding.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(trends.round(3).to_string(index=False))
    p5 = pieces[(pieces.length == 5) & (pieces.f_window == "station_mean")]
    print(p5.pivot_table(index=["stage", "start"], columns="group", values="beta_F").round(2).to_string())
    for stage in ("first", "full"):
        t = trends[(trends.stage == stage) & (trends.model == "F") & (trends.f_window == "station_mean")].set_index(["length", "group"])
        s1 = t.loc[(5, "warm"), "ci_low"] > 0 and all(t.loc[(L, "warm"), "trend_per_decade"] > 0 for L in (4, 6))
        s2 = t.loc[(5, "warm_minus_cold"), "ci_low"] > 0
        print(f"{stage}: S1 weakening at warm (CI>0, same sign 4/6) = {s1}; S2 warm>cold = {s2}")


if __name__ == "__main__":
    main()
