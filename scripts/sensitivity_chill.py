"""H70: does a chill-dependent warmth requirement explain the stronger spring response (H68)?

Declared in docs/research_log.md (H70) before running.

Per station group (warm / middle / cold, as H68):
  fixed model: bloom when the heat sum from 1 Feb (base 5 C) reaches the station mean
  chill model: requirement R = a_station + g * CD (CD = Nov-Feb days with mean 0-7.2 C)
Emulated bloom dates from each model are put through the H68 analysis unchanged
(5-year pieces, pooled within-piece regression on F, WLS trend across pieces).
2,000 station-cluster bootstraps refit g and re-emulate.

Outputs (data/): sensitivity_chill_tests.csv, sensitivity_chill_pieces.csv.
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
SEED = 20261214
N_BOOT = 2000
FEB1 = 32
NDAYS = 120


def heat_paths(df, series):
    cum = np.full((len(df), NDAYS), np.nan)
    for i, (st, s) in enumerate(zip(df.station, df.season)):
        g, _ = cp.gdd_path(series, st, s)
        g = g[:NDAYS]
        cum[i, :len(g)] = g
        if len(g) < NDAYS:
            cum[i, len(g):] = g[-1] if len(g) else np.nan
    return cum


def emulate(cum, R):
    hit = cum >= R[:, None]
    idx = hit.argmax(axis=1).astype(float)
    idx[~hit.any(axis=1)] = np.nan
    return FEB1 + idx


class Setup:
    def __init__(self, df, cum):
        self.df = df.reset_index(drop=True)
        self.cum = cum
        self.wins = ws.windows(5)
        self.mid = np.array([(a + b) / 2 for a, b in self.wins])
        self.stations = {g: sorted(self.df[self.df.group == g].station.unique()) for g in ws.GROUPS}
        allst = sorted(self.df.station.unique())
        self.st_index = {s: i for i, s in enumerate(allst)}
        self.sid = self.df.station.map(self.st_index).to_numpy()
        self.nst = len(allst)
        piece = np.full(len(self.df), -1)
        for k, (a, b) in enumerate(self.wins):
            piece[self.df.season.between(a, b).to_numpy()] = k
        self.piece = piece
        self.cell = np.where(piece >= 0, self.sid * len(self.wins) + piece, -1)
        self.ncell = self.nst * len(self.wins)
        self.F = self.df.F.to_numpy(float)
        self.CD = self.df.CD.to_numpy(float)
        self.G = self.df.gdd_at_bloom.to_numpy(float)
        self.season = self.df.season.to_numpy(float)
        self.group_of_station = {self.st_index[s]: g for g in ws.GROUPS for s in self.stations[g]}

    def station_mult(self, mults):
        m = np.zeros(self.nst)
        for g in ws.GROUPS:
            for s, c in mults[g].items():
                m[self.st_index[s]] = c
        return m

    def within_slope(self, x, y, m, members):
        """Pooled within-station slope of y on x over the given station ids, weighted by multiplicity."""
        ok = np.isfinite(x) & np.isfinite(y) & np.isin(self.sid, members)
        sid = self.sid[ok]
        n = np.bincount(sid, minlength=self.nst)
        mx = np.bincount(sid, x[ok], self.nst) / np.maximum(n, 1)
        my = np.bincount(sid, y[ok], self.nst) / np.maximum(n, 1)
        xc, yc = x[ok] - mx[sid], y[ok] - my[sid]
        w = m[sid]
        return np.sum(w * xc * yc) / np.sum(w * xc * xc), mx, my

    def requirement(self, m, chill):
        R = np.full(len(self.df), np.nan)
        gs = {}
        for g in ws.GROUPS:
            mem = np.array([self.st_index[s] for s in self.stations[g]])
            if chill:
                slope, mx, my = self.within_slope(self.CD, self.G, m, mem)
                a = my - slope * mx
            else:
                slope = 0.0
                n = np.bincount(self.sid, minlength=self.nst)
                a = np.bincount(self.sid, self.G, self.nst) / np.maximum(n, 1)
            rows = np.isin(self.sid, mem)
            R[rows] = a[self.sid[rows]] + slope * self.CD[rows]
            gs[g] = slope
        return R, gs

    def piece_trends(self, D, m):
        """H68 pooled within-piece slope of D on F per group, and its WLS trend per decade."""
        ok = (self.cell >= 0) & np.isfinite(D) & np.isfinite(self.F)
        c = self.cell[ok]
        n = np.bincount(c, minlength=self.ncell)
        mF = np.bincount(c, self.F[ok], self.ncell) / np.maximum(n, 1)
        mD = np.bincount(c, D[ok], self.ncell) / np.maximum(n, 1)
        Fc, Dc = self.F[ok] - mF[c], D[ok] - mD[c]
        Sxx = np.bincount(c, Fc * Fc, self.ncell)
        Sxy = np.bincount(c, Fc * Dc, self.ncell)
        valid = n >= ws.MIN_IN_PIECE
        Sxx, Sxy = np.where(valid, Sxx, 0), np.where(valid, Sxy, 0)
        K = len(self.wins)
        Sxx, Sxy, valid = Sxx.reshape(self.nst, K), Sxy.reshape(self.nst, K), valid.reshape(self.nst, K)
        out = {}
        for g in ws.GROUPS:
            mem = np.array([self.st_index[s] for s in self.stations[g]])
            w = m[mem][:, None]
            num, den = (w * Sxy[mem]).sum(0), (w * Sxx[mem]).sum(0)
            nst = (w * valid[mem]).sum(0)
            beta = np.where((den > 0) & (nst >= 3), num / np.where(den > 0, den, 1), np.nan)
            out[g] = {"beta": beta, "trend": ws.wls_trend(self.mid, beta, np.where(np.isfinite(beta), den, 0))}
        out["avg_trend"] = float(np.nanmean([out[g]["trend"] for g in ws.GROUPS]))
        return out

    def cd_trend(self, m):
        out = {}
        for g in ws.GROUPS:
            mem = np.array([self.st_index[s] for s in self.stations[g]])
            out[g] = self.within_slope(self.season, self.CD, m, mem)[0] * 10
        return out

    def run(self, m):
        res = {"obs": self.piece_trends(self.df.D.to_numpy(float), m)}
        for name, chill in (("fixed", False), ("chill", True)):
            R, gs = self.requirement(m, chill)
            D = emulate(self.cum, R)
            res[name] = self.piece_trends(D, m)
            res[name]["g"] = gs
            res[name]["D"] = D
        res["g_pooled"] = float(np.mean(list(res["chill"]["g"].values())))
        res["cd"] = self.cd_trend(m)
        return res


def analyse(stage, rng):
    df, series = ws.panel(stage)
    df = df[df.season.between(ws.START, ws.END)].reset_index(drop=True)
    S = Setup(df, heat_paths(df, series))
    point = S.run(np.ones(S.nst))
    boots = []
    for _ in range(N_BOOT):
        m = np.zeros(S.nst)
        for g in ws.GROUPS:
            mem = np.array([S.st_index[s] for s in S.stations[g]])
            u, c = np.unique(rng.choice(mem, len(mem), replace=True), return_counts=True)
            m[u] = c
        r = S.run(m)
        r["fixed"].pop("D"), r["chill"].pop("D")
        boots.append(r)

    def row(q, g, val, f):
        v = np.array([f(b) for b in boots], float)
        return {"stage": stage, "quantity": q, "group": g, "value": val,
                "ci_low": np.nanpercentile(v, 2.5), "ci_high": np.nanpercentile(v, 97.5)}

    rows = []
    for g in ws.GROUPS:
        rows.append(row("g_gdd_per_chill_day", g, point["chill"]["g"][g], lambda b, g=g: b["chill"]["g"][g]))
        rows.append(row("cd_trend_per_decade", g, point["cd"][g], lambda b, g=g: b["cd"][g]))
        for mod in ("obs", "fixed", "chill"):
            rows.append(row(f"trend_{mod}", g, point[mod][g]["trend"], lambda b, g=g, mod=mod: b[mod][g]["trend"]))
    rows.append(row("g_gdd_per_chill_day", "pooled", point["g_pooled"], lambda b: b["g_pooled"]))
    for mod in ("obs", "fixed", "chill"):
        rows.append(row(f"trend_{mod}", "average", point[mod]["avg_trend"], lambda b, mod=mod: b[mod]["avg_trend"]))
    rows.append(row("chill_minus_fixed", "average", point["chill"]["avg_trend"] - point["fixed"]["avg_trend"],
                    lambda b: b["chill"]["avg_trend"] - b["fixed"]["avg_trend"]))
    pieces = []
    for g in ws.GROUPS:
        for k, (a, b) in enumerate(S.wins):
            pieces.append({"stage": stage, "group": g, "start": a, "end": b, "mid": S.mid[k],
                           **{f"beta_{mod}": point[mod][g]["beta"][k] for mod in ("obs", "fixed", "chill")}})
    fit = {mod: float(np.sqrt(np.nanmean((point[mod]["D"] - df.D) ** 2))) for mod in ("fixed", "chill")}
    print(f"{stage}: in-sample RMSE of emulated dates {fit}; missing "
          f"{ {mod: int(np.isnan(point[mod]['D']).sum()) for mod in ('fixed', 'chill')} }", flush=True)
    return pd.DataFrame(rows), pd.DataFrame(pieces)


def decision(t):
    out = []
    for stage in ("first", "full"):
        s = t[t.stage == stage].set_index(["quantity", "group"])
        c1 = s.loc[("g_gdd_per_chill_day", "pooled"), "ci_high"] < 0
        ch = s.loc[("trend_chill", "average")]
        neg = ch.ci_high < 0
        half = ch.value <= 0.5 * s.loc[("trend_obs", "average"), "value"]
        c4 = s.loc[("chill_minus_fixed", "average"), "ci_high"] < 0
        v = "explains" if c1 and neg and half and c4 else "partly" if c1 and neg else "not explained"
        out.append(f"{stage}: g<0={c1}; chill trend CI<0={neg}; >= half observed={half}; chill<fixed={c4} -> {v}")
    return out


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    T, P = [], []
    for stage in ("first", "full"):
        t, p = analyse(stage, rng)
        T.append(t), P.append(p)
    tests, pieces = pd.concat(T), pd.concat(P)
    tests.to_csv(DATA / "sensitivity_chill_tests.csv", index=False, float_format="%.4g")
    pieces.to_csv(DATA / "sensitivity_chill_pieces.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(tests.round(3).to_string(index=False))
    print(pieces.groupby(["stage", "group"])[["beta_obs", "beta_fixed", "beta_chill"]].mean().round(2).to_string())
    print("\n".join(decision(tests)))


if __name__ == "__main__":
    main()
