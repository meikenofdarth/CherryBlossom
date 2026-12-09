"""H71: day length, temperature-response shape and measurement as explanations of H68.

Declared in docs/research_log.md (H71) before running.

A  photothermal units max(0, T-5) * L/12 (day length from latitude), chill and no-chill requirement
B1 sigmoid forcing rate 28.4/(1+exp(-0.185(T-18.4))), chill requirement
B2 linear rate, base 0 C, chill requirement
   -> emulated bloom dates through the H68 five-year analysis (as H70)
C1 observed trend without station-pieces holding a temperature homogeneity break
C2 F instrumented by the mean F of the other stations in the group that season
C3 trend in within-piece variance of F

Outputs (data/): sensitivity_remaining_tests.csv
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
import sensitivity_chill as sc  # noqa: E402

DATA = ROOT / "data"
SEED = 20261215
N_BOOT = 2000


def daylength(lat, doy):
    th = 0.2163108 + 2 * np.arctan(0.9671396 * np.tan(0.00860 * (doy - 186)))
    ph = np.arcsin(0.39795 * np.cos(th))
    la = np.deg2rad(lat)
    x = (np.sin(np.deg2rad(0.8333)) + np.sin(la) * np.sin(ph)) / (np.cos(la) * np.cos(ph))
    return 24 - 24 / np.pi * np.arccos(np.clip(x, -1, 1))


def temps(df, series):
    T = np.full((len(df), sc.NDAYS), np.nan)
    for i, (st, s) in enumerate(zip(df.station, df.season)):
        t = series[(st, s)].loc[f"{s}-02-01":f"{s}-05-31"].interpolate(limit=3, limit_direction="both")
        v = t.to_numpy(float)[:sc.NDAYS]
        T[i, :len(v)] = v
    return np.nan_to_num(T, nan=np.nanmean(T))


def rates(df, T, kind):
    if kind in ("photo_chill", "photo_nochill"):
        doy = sc.FEB1 + np.arange(sc.NDAYS)
        L = daylength(df.Latitude.to_numpy(float)[:, None], doy[None, :])
        return np.clip(T - 5, 0, None) * L / 12
    if kind == "sigmoid":
        return 28.4 / (1 + np.exp(-0.185 * (T - 18.4)))
    if kind == "base0":
        return np.clip(T, 0, None)
    raise ValueError(kind)


class Emu(sc.Setup):
    """H70 setup with a different development rate; requirement fitted to the new cumulative sum."""

    def __init__(self, df, cum, chill):
        super().__init__(df, cum)
        i = (df.D.to_numpy(int) - sc.FEB1).clip(0, sc.NDAYS - 1)
        self.G = cum[np.arange(len(df)), i]
        self.use_chill = chill

    def run(self, m):
        R, _ = self.requirement(m, self.use_chill)
        return {"emu": self.piece_trends(sc.emulate(self.cum, R), m)}


class Obs(sc.Setup):
    """Observed-date variants: break-free pieces, instrumented F, F variance."""

    def __init__(self, df, cum, broken):
        super().__init__(df, cum)
        self.D = df.D.to_numpy(float)
        self.D_clean = np.where(broken, np.nan, self.D)
        g = df.groupby(["group", "season"]).F
        s, n = g.transform("sum").to_numpy(), g.transform("count").to_numpy()
        self.Z = np.where(n > 1, (s - self.F) / np.maximum(n - 1, 1), np.nan)

    def iv_trends(self, m):
        ok = (self.cell >= 0) & np.isfinite(self.Z) & np.isfinite(self.F)
        c = self.cell[ok]
        n = np.bincount(c, minlength=self.ncell)
        dm = lambda v: v[ok] - (np.bincount(c, v[ok], self.ncell) / np.maximum(n, 1))[c]  # noqa: E731
        Fc, Dc, Zc = dm(self.F), dm(self.D), dm(self.Z)
        valid = (n >= ws.MIN_IN_PIECE).reshape(self.nst, -1)
        Szd = np.bincount(c, Zc * Dc, self.ncell).reshape(self.nst, -1) * valid
        Szf = np.bincount(c, Zc * Fc, self.ncell).reshape(self.nst, -1) * valid
        Sff = np.bincount(c, Fc * Fc, self.ncell).reshape(self.nst, -1) * valid
        cnt = (n.reshape(self.nst, -1) - 1).clip(0) * valid
        out = {}
        for g in ws.GROUPS:
            mem = np.array([self.st_index[s] for s in self.stations[g]])
            w = m[mem][:, None]
            num, den = (w * Szd[mem]).sum(0), (w * Szf[mem]).sum(0)
            beta = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
            var = (w * Sff[mem]).sum(0) / np.maximum((w * cnt[mem]).sum(0), 1)
            out[g] = {"iv": ws.wls_trend(self.mid, beta, np.where(np.isfinite(beta), den ** 2 / np.maximum((w * Sff[mem]).sum(0), 1e-9), 0)),
                      "fvar": ws.wls_trend(self.mid, var, np.ones_like(var))}
        return out

    def run(self, m):
        res = {"obs": self.piece_trends(self.D, m), "clean": self.piece_trends(self.D_clean, m)}
        iv = self.iv_trends(m)
        res["iv"] = {g: {"trend": iv[g]["iv"]} for g in ws.GROUPS}
        res["iv"]["avg_trend"] = float(np.nanmean([iv[g]["iv"] for g in ws.GROUPS]))
        res["fvar"] = {g: {"trend": iv[g]["fvar"]} for g in ws.GROUPS}
        res["fvar"]["avg_trend"] = float(np.nanmean([iv[g]["fvar"] for g in ws.GROUPS]))
        return res


def broken_cells(df):
    br = cf.homogeneity_breaks()
    flag = np.zeros(len(df), bool)
    for a, b in ws.windows(5):
        lo, hi = pd.Timestamp(f"{a - 1}-11-01"), pd.Timestamp(f"{b}-05-31")
        bad = set(br.loc[(br.break_date > lo) & (br.break_date <= hi), "station"])
        flag |= (df.season.between(a, b) & df.station.isin(bad)).to_numpy()
    return flag


def boot(setups, rng, stage):
    base = next(iter(setups.values()))
    points = {k: S.run(np.ones(S.nst)) for k, S in setups.items()}
    draws = {k: [] for k in setups}
    for _ in range(N_BOOT):
        m = np.zeros(base.nst)
        for g in ws.GROUPS:
            mem = np.array([base.st_index[s] for s in base.stations[g]])
            u, c = np.unique(rng.choice(mem, len(mem), replace=True), return_counts=True)
            m[u] = c
        for k, S in setups.items():
            draws[k].append(S.run(m))
    rows = []
    for k in setups:
        for key in points[k]:
            for g in list(ws.GROUPS) + ["average"]:
                get = (lambda r, key=key: r[key]["avg_trend"]) if g == "average" else \
                      (lambda r, key=key, g=g: r[key][g]["trend"])
                v = np.array([get(r) for r in draws[k]], float)
                rows.append({"stage": stage, "variant": k if key == "emu" else key, "group": g,
                             "trend": get(points[k]), "ci_low": np.nanpercentile(v, 2.5),
                             "ci_high": np.nanpercentile(v, 97.5)})
    return pd.DataFrame(rows)


def decision(t):
    out = []
    for v in ("photo_chill", "photo_nochill", "sigmoid", "base0"):
        res = []
        for stage in ("first", "full"):
            s = t[(t.stage == stage) & (t.group == "average")].set_index("variant")
            r = s.loc[v]
            res.append((r.ci_high < 0, r.trend <= 0.5 * s.loc["obs", "trend"]))
        verdict = "explains" if all(a and b for a, b in res) else "partly" if any(a for a, _ in res) else "not explained"
        out.append(f"{v}: {res} -> {verdict}")
    res = []
    for stage in ("first", "full"):
        s = t[(t.stage == stage) & (t.group == "average")].set_index("variant")
        res.append((s.loc["clean", "ci_high"] < 0, s.loc["iv", "ci_high"] < 0,
                    s.loc["iv", "trend"] > 0.5 * s.loc["obs", "trend"]))
    na = all(a and b for a, b, _ in res)
    contrib = any(c for _, _, c in res)
    out.append(f"measurement: clean CI<0, IV CI<0, IV < half observed = {res} -> "
               f"{'not a measurement artefact' if na else 'measurement may matter'}"
               f"{'; measurement contributes' if contrib else ''}")
    return out


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    T_all = []
    for stage in ("first", "full"):
        df, series = ws.panel(stage)
        df = df[df.season.between(ws.START, ws.END)].reset_index(drop=True)
        T = temps(df, series)
        setups = {}
        for kind in ("photo_chill", "photo_nochill", "sigmoid", "base0"):
            setups[kind] = Emu(df, np.cumsum(rates(df, T, kind), axis=1), chill=kind != "photo_nochill")
        flag = broken_cells(df)
        print(f"{stage}: {flag.mean():.1%} of station-seasons in pieces with a break", flush=True)
        setups["observed"] = Obs(df, sc.heat_paths(df, series), flag)
        T_all.append(boot(setups, rng, stage))
    t = pd.concat(T_all)
    t.to_csv(DATA / "sensitivity_remaining_tests.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(t[t.group == "average"].round(3).to_string(index=False))
    print(t[t.group != "average"].pivot_table(index=["stage", "variant"], columns="group", values="trend").round(3).to_string())
    print("\n".join(decision(t)))


if __name__ == "__main__":
    main()
