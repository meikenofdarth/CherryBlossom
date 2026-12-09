"""H69: does heat-sum logic explain why bloom became more sensitive to spring warmth (H68)?

Declared in docs/research_log.md (H69) before running.

If bloom occurs when the integral of (T - Tb) from t0 to D reaches a fixed
requirement, a uniform +1 C shifts bloom by S = -(D - t0) / (T(D) - Tb) days.
Per station and 5-year piece: D = mean bloom DOY in the piece, T = the piece's
mean daily temperature curve (1 Feb - 31 May, 15-day running mean), t0 = 1 Feb,
Tb = 5 C. Group-piece S_pred = average over stations weighted as the H68 pooled
beta (within-piece F variance). Cells with T(D) - Tb < 1 C are excluded.

Outputs (data/): sensitivity_heatsum_pieces.csv, sensitivity_heatsum_tests.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402
import chill_threshold_full as cf  # noqa: E402
import window_sensitivity as ws  # noqa: E402

DATA = ROOT / "data"
SEED = 20261213
N_BOOT = 2000
FEB1 = 32
NDAYS = 120


def curve(series, st, seasons):
    rows = []
    for s in seasons:
        t = series.get((st, s))
        if t is None:
            continue
        v = t.loc[f"{s}-02-01":f"{s}-05-31"].to_numpy(float)[:NDAYS]
        if len(v) == NDAYS:
            rows.append(v)
    if not rows:
        return None
    m = np.nanmean(np.array(rows), axis=0)
    return pd.Series(m).rolling(15, center=True, min_periods=8).mean().to_numpy()


def s_pred(D, cur, tb, t0):
    i = int(round(D)) - FEB1
    if cur is None or i < 0 or i >= NDAYS or not np.isfinite(cur[i]) or cur[i] - tb < 1:
        return np.nan
    return -(D - t0) / (cur[i] - tb)


def cells(df, series, wins, tb, t0):
    full_D = df.groupby("station").D.mean()
    full_cur = {st: curve(series, st, sorted(g.season)) for st, g in df.groupby("station")}
    rows = []
    for k, (a, b) in enumerate(wins):
        d = df[df.season.between(a, b)]
        for st, g in d.groupby("station"):
            if len(g) < ws.MIN_IN_PIECE:
                continue
            cur = curve(series, st, sorted(g.season))
            D = g.D.mean()
            rows.append({"k": k, "station": st, "group": g.group.iloc[0], "D": D,
                         "S_pred": s_pred(D, cur, tb, t0),
                         "S_temp_only": s_pred(full_D[st], cur, tb, t0),
                         "S_timing_only": s_pred(D, full_cur[st], tb, t0)})
    return pd.DataFrame(rows)


def cell_arrays(c, con, wins, members, col):
    """Station x piece arrays of S values and H68 pooling weights (0 where missing)."""
    idx = {st: i for i, st in enumerate(members)}
    V = np.full((len(members), len(wins)), np.nan)
    W = np.zeros((len(members), len(wins)))
    for r in c[c.station.isin(members)].itertuples():
        v = getattr(r, col)
        w = con.get((r.k, r.station), (np.zeros((3, 3)),))[0][0, 0]
        if np.isfinite(v) and w > 0:
            V[idx[r.station], r.k], W[idx[r.station], r.k] = v, w
    return V, W


def group_series(arrs, m):
    V, W = arrs
    Wm = W * m[:, None]
    den = Wm.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, np.nansum(np.nan_to_num(V) * Wm, axis=0) / den, np.nan)


def ols_trend(mid, y):
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return np.nan
    return float(np.polyfit(mid[ok] / 10, y[ok], 1)[0])


def analyse(df, series, stage, tb, t0, rng, label):
    wins = ws.windows(5)
    mid = np.array([(a + b) / 2 for a, b in wins])
    con = ws.contributions(df, wins)
    c = cells(df, series, wins, tb, t0)
    stations = {g: sorted(df[df.group == g].station.unique()) for g in ws.GROUPS}
    cols = ("S_pred", "S_temp_only", "S_timing_only")
    arrs = {(g, col): cell_arrays(c, con, wins, stations[g], col) for g in ws.GROUPS for col in cols}

    def run(mults):
        res = {}
        for g in ws.GROUPS:
            r = ws.piece_betas(con, wins, stations[g], mults[g])
            beta = np.array([r[k][0] for k in range(len(wins))])
            m = np.array([mults[g].get(st, 0) for st in stations[g]], float)
            res[g] = {"beta": beta, **{col: group_series(arrs[(g, col)], m) for col in cols}}
        allg = {key: np.concatenate([res[g][key] - np.nanmean(res[g][key]) for g in ws.GROUPS])
                for key in ("beta", "S_pred")}
        ok = np.isfinite(allg["beta"]) & np.isfinite(allg["S_pred"])
        res["corr"] = float(np.corrcoef(allg["beta"][ok], allg["S_pred"][ok])[0, 1])
        for g in ws.GROUPS:
            for key in ("beta",) + cols:
                res[g][f"trend_{key}"] = ols_trend(mid, res[g][key])
        for key in ("beta",) + cols:
            res[f"pooled_trend_{key}"] = float(np.nanmean([res[g][f"trend_{key}"] for g in ws.GROUPS]))
        return res

    point = run({g: {s: 1 for s in stations[g]} for g in ws.GROUPS})
    boots = []
    for _ in range(N_BOOT):
        mults = {}
        for g in ws.GROUPS:
            u, n = np.unique(rng.choice(stations[g], len(stations[g]), replace=True), return_counts=True)
            mults[g] = dict(zip(u, n))
        boots.append(run(mults))

    def ci(f):
        v = np.array([f(b) for b in boots], float)
        return np.nanpercentile(v, 2.5), np.nanpercentile(v, 97.5)

    tests = []
    for g in ws.GROUPS:
        for key in ("beta",) + cols:
            lo, hi = ci(lambda b: b[g][f"trend_{key}"])
            tests.append({"stage": stage, "variant": label, "quantity": f"trend_{key}", "group": g,
                          "value": point[g][f"trend_{key}"], "ci_low": lo, "ci_high": hi})
    for key in ("beta",) + cols:
        lo, hi = ci(lambda b: b[f"pooled_trend_{key}"])
        tests.append({"stage": stage, "variant": label, "quantity": f"trend_{key}", "group": "pooled",
                      "value": point[f"pooled_trend_{key}"], "ci_low": lo, "ci_high": hi})
    lo, hi = ci(lambda b: b["corr"])
    tests.append({"stage": stage, "variant": label, "quantity": "corr_beta_Spred", "group": "within_group",
                  "value": point["corr"], "ci_low": lo, "ci_high": hi})
    pieces = []
    for g in ws.GROUPS:
        for k, (a, b) in enumerate(wins):
            pieces.append({"stage": stage, "variant": label, "group": g, "start": a, "end": b, "mid": mid[k],
                           "beta": point[g]["beta"][k], **{col: point[g][col][k] for col in cols},
                           "mean_D": c[(c.k == k) & (c.group == g)].D.mean()})
    return pd.DataFrame(pieces), pd.DataFrame(tests)


def decision(t):
    out = []
    for stage in ("first", "full"):
        s = t[(t.stage == stage) & (t.variant == "primary")].set_index(["quantity", "group"])
        c1 = all(s.loc[("trend_S_pred", g), "ci_high"] < 0 for g in ws.GROUPS)
        c2 = s.loc[("trend_S_pred", "pooled"), "value"] <= 0.5 * s.loc[("trend_beta", "pooled"), "value"]
        c3 = s.loc[("corr_beta_Spred", "within_group"), "ci_low"] > 0
        n_neg = sum(s.loc[("trend_S_pred", g), "ci_high"] < 0 for g in ws.GROUPS)
        v = "explains" if c1 and c2 and c3 else "partly" if c1 else "not explained" if n_neg < 2 else "partly (some groups)"
        out.append(f"{stage}: P1 all groups CI<0={c1}; pooled >= half observed={c2}; P2 corr CI>0={c3} -> {v}")
    return out


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    P, T = [], []
    for stage in ("first", "full"):
        df, series = ws.panel(stage)
        for label, tb, t0 in (("primary", 5.0, FEB1), ("Tb3", 3.0, FEB1), ("t0_Jan1", 5.0, 1)):
            p, t = analyse(df, series, stage, tb, t0, rng, label)
            P.append(p), T.append(t)
            print(f"{stage}/{label} done", flush=True)
    pieces, tests = pd.concat(P), pd.concat(T)
    pieces.to_csv(DATA / "sensitivity_heatsum_pieces.csv", index=False, float_format="%.4g")
    tests.to_csv(DATA / "sensitivity_heatsum_tests.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(tests.round(3).to_string(index=False))
    print(pieces[pieces.variant == "primary"].pivot_table(index=["stage", "start"], columns="group",
                                                           values=["beta", "S_pred"]).round(2).to_string())
    print("\n".join(decision(tests)))


if __name__ == "__main__":
    main()
