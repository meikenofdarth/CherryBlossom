"""H67: does the Kuroshio path add anything to bloom prediction beyond air temperature?

Declared in docs/research_log.md (H67) before the data were downloaded.

Kuroshio inputs (data/raw/kuroshio/, JMA, monthly "YYYY-MM value", blanks = missing):
  kuro_slat.txt  southernmost latitude of the path off Tokai (136-140E)
  ksur.txt       Kushimoto - Uragami sea-level difference
Per bloom season s (Dec s-1 to Mar s, >= 2 of 4 months present):
  K_lat     -(mean latitude), standardised (higher = more meander-like)  [primary]
  K_meander share of months inside the official large-meander periods (s >= 1966)
  K_tide    mean sea-level difference, standardised
Outcome: residuals of the pooled H62 M2 hinge model (station intercepts, theta refitted).
Primary: d_s = mean residual (exposed) - mean residual (control), regressed on K;
moving-block bootstrap over seasons (block 5).

Exploratory (added after the declared result): time-shift placebo for the
holdout gain. K_lat is rolled by random offsets (5 to n-5 seasons, 200 draws),
which keeps its persistence but breaks its alignment with real years.

Outputs (data/): kuroshio_season_index.csv, kuroshio_did.csv,
kuroshio_summary.csv, kuroshio_holdout.csv, kuroshio_placebo.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402
import chill_threshold_full as cf  # noqa: E402
import winter_cancel_whatif as wc  # noqa: E402

DATA = ROOT / "data"
RAW = DATA / "raw" / "kuroshio"
SEED = 20261211
N_BOOT = 2000
BLOCK = 5
FIRST_SEASON, LAST_SEASON = 1962, 2024
TRAIN_END = 2000
EXPOSED = ["Shiomizumaki", "Owase", "Hamamatsu", "Shizuoka", "Oshima", "Miyakejima", "Hachijojima",
           "Tateyama", "Choshi"]
EXPOSED_WIDE = EXPOSED + ["Wakayama", "Tsu", "Nagoya", "Yokohama", "Tokyo"]
MEANDERS = [("1975-08", "1980-03"), ("1981-11", "1984-05"), ("1986-12", "1988-07"), ("1989-12", "1990-12"),
            ("2004-07", "2005-08"), ("2017-08", "2025-04")]


def read_monthly(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        rows.append({"month": pd.Period(parts[0], "M"), "value": float(parts[1]) if len(parts) > 1 else np.nan})
    return pd.DataFrame(rows).set_index("month").value


def season_index():
    lat, tide = read_monthly(RAW / "kuro_slat.txt"), read_monthly(RAW / "ksur.txt")
    in_meander = pd.Series(False, index=pd.period_range("1961-01", "2025-12", freq="M"))
    for a, b in MEANDERS:
        in_meander[pd.Period(a, "M"):pd.Period(b, "M")] = True
    rows = []
    for s in range(FIRST_SEASON, LAST_SEASON + 1):
        months = pd.period_range(f"{s - 1}-12", f"{s}-03", freq="M")
        la, ti = lat.reindex(months), tide.reindex(months)
        rows.append({"season": s, "lat_mean": la.mean() if la.notna().sum() >= 2 else np.nan,
                     "tide_mean": ti.mean() if ti.notna().sum() >= 2 else np.nan,
                     "meander_share": float(in_meander[months].mean()) if s >= 1966 else np.nan})
    k = pd.DataFrame(rows)
    z = lambda x: (x - x.mean()) / x.std()  # noqa: E731
    k["K_lat"] = z(-k.lat_mean)
    k["K_tide"] = z(k.tide_mean)
    k["K_meander"] = k.meander_share
    return k


def residual_panel(stage):
    panel, series = cp.build_panel(stage, 12)
    df = cp.add_forcing(panel, series, panel.groupby("station").D.mean()).dropna(subset=["F"])
    cps, _ = wc.station_stats(df)
    k, b, _ = wc.fit(cps, sorted(cps))
    th = cp.THETA_GRID[k]
    df["H"] = np.maximum(0, df.Tw - th)
    X = df[["F", "Tw", "H"]].to_numpy()
    dev = X - df.groupby("station")[["F", "Tw", "H"]].transform("mean").to_numpy()
    df["resid"] = (df.D - df.groupby("station").D.transform("mean")) - dev @ b
    df["Tw_anom"] = df.Tw - df.groupby("station").Tw.transform("mean")
    df["F_anom"] = df.F - df.groupby("station").F.transform("mean")
    return df, th


def did_series(df, exposed, col):
    d = df[df.season.between(FIRST_SEASON, LAST_SEASON)]
    e = d[d.station.isin(exposed)].groupby("season")[col].agg(["mean", "size"])
    c = d[~d.station.isin(exposed)].groupby("season")[col].agg(["mean", "size"])
    m = e.join(c, lsuffix="_exp", rsuffix="_ctl")
    m = m[(m.size_exp >= 3) & (m.size_ctl >= 10)]
    return (m.mean_exp - m.mean_ctl).rename("d")


def block_boot_slope(x, y, rng):
    n = len(x)
    xc = x - x.mean()
    slope = float(xc @ (y - y.mean()) / (xc @ xc))
    starts = np.arange(n - BLOCK + 1)
    bs = []
    for _ in range(N_BOOT):
        idx = np.concatenate([np.arange(s, s + BLOCK) for s in rng.choice(starts, int(np.ceil(n / BLOCK)))])[:n]
        xb, yb = x[idx], y[idx]
        xbc = xb - xb.mean()
        bs.append(xbc @ (yb - yb.mean()) / (xbc @ xbc))
    return slope, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5)


def holdout(df, kidx, exposed):
    d = df.merge(kidx[["season", "K_lat"]], on="season").dropna(subset=["K_lat"])
    d["KX"] = d.K_lat * d.station.isin(exposed)
    tr, te = d[d.season <= TRAIN_END], d[(d.season > TRAIN_END) & d.station.isin(exposed)]
    stations = sorted(tr.station.unique())
    te = te[te.station.isin(stations)]

    def design(x, th, extra):
        cols = [(x.station == s).astype(float).to_numpy() for s in stations]
        cols += [x.F.to_numpy(), x.Tw.to_numpy(), np.maximum(0, x.Tw.to_numpy() - th)]
        if extra:
            cols.append(x.KX.to_numpy())
        return np.column_stack(cols)

    out = {}
    for name, extra in (("M2", False), ("M2_K", True)):
        best = None
        for th in cp.THETA_GRID:
            X = design(tr, th, extra)
            b = np.linalg.lstsq(X, tr.D.to_numpy(), rcond=None)[0]
            sse = float(np.sum((tr.D.to_numpy() - X @ b) ** 2))
            if best is None or sse < best[0]:
                best = (sse, th, b)
        out[name] = te.D.to_numpy() - design(te, best[1], extra) @ best[2]
        if extra:
            k_coef = best[2][-1]
    te = te.assign(err_M2=out["M2"], err_M2_K=out["M2_K"])
    r = te.groupby("station").apply(lambda g: pd.Series({
        "n": len(g), "rmse_M2": np.sqrt(np.mean(g.err_M2 ** 2)), "rmse_M2_K": np.sqrt(np.mean(g.err_M2_K ** 2))}),
        include_groups=False).reset_index()
    r["diff"] = r.rmse_M2_K - r.rmse_M2
    return r, k_coef


def placebo(df, kidx, stage, rng, n=200):
    valid = kidx.dropna(subset=["K_lat"])
    vals = valid.K_lat.to_numpy()
    rows = []
    for _ in range(n):
        off = int(rng.integers(5, len(vals) - 5))
        sh = kidx.assign(K_lat=kidx.season.map(dict(zip(valid.season, np.roll(vals, off)))))
        h, _ = holdout(df, sh, EXPOSED)
        rows.append({"stage": stage, "offset": off, "n_improved": int((h["diff"] < 0).sum()),
                     "median_diff": float(h["diff"].median())})
    return pd.DataFrame(rows)


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    kidx = season_index()
    kidx.to_csv(DATA / "kuroshio_season_index.csv", index=False, float_format="%.4g")
    print(kidx.describe().round(2).to_string())
    summ, dids, hos, pls = [], [], [], []
    for stage in ("first", "full"):
        df, th = residual_panel(stage)
        print(f"\n{stage}: {df.station.nunique()} stations, theta {th}; exposed present: "
              f"{sorted(set(EXPOSED) & set(df.station))}")
        for group_name, group in (("exposed", EXPOSED), ("exposed_wide", EXPOSED_WIDE)):
            for outcome in ("resid", "Tw_anom", "F_anom"):
                d = did_series(df, group, outcome)
                dids.append(d.reset_index().assign(stage=stage, group=group_name, outcome=outcome))
                for kname in ("K_lat", "K_meander", "K_tide"):
                    if outcome != "resid" and kname != "K_lat":
                        continue
                    if group_name == "exposed_wide" and (outcome != "resid" or kname != "K_lat"):
                        continue
                    m = kidx.set_index("season")[kname].to_frame().join(d, how="inner").dropna()
                    sl, lo, hi = block_boot_slope(m[kname].to_numpy(), m.d.to_numpy(), rng)
                    summ.append({"stage": stage, "group": group_name, "outcome": outcome, "predictor": kname,
                                 "n_seasons": len(m), "slope": sl, "ci_low": lo, "ci_high": hi,
                                 "corr": float(np.corrcoef(m[kname], m.d)[0, 1])})
        h, kc = holdout(df, kidx, EXPOSED)
        hos.append(h.assign(stage=stage, k_coef_train=kc))
        pls.append(placebo(df, kidx, stage, np.random.default_rng(SEED + 1)))
        print(h.round(3).to_string(index=False))
    sm = pd.DataFrame(summ)
    sm.to_csv(DATA / "kuroshio_summary.csv", index=False, float_format="%.4g")
    pd.concat(dids).to_csv(DATA / "kuroshio_did.csv", index=False, float_format="%.4g")
    ho = pd.concat(hos)
    ho.to_csv(DATA / "kuroshio_holdout.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print("\n" + sm.round(3).to_string(index=False))
    ok = []
    for stage in ("first", "full"):
        r = sm[(sm.stage == stage) & (sm.group == "exposed") & (sm.outcome == "resid") & (sm.predictor == "K_lat")].iloc[0]
        ci_ex0 = r.ci_low > 0 or r.ci_high < 0
        n_imp = int((ho[ho.stage == stage]["diff"] < 0).sum())
        ok.append(ci_ex0 and n_imp >= 6)
        print(f"{stage}: primary slope {r.slope:+.3f} [{r.ci_low:+.3f}, {r.ci_high:+.3f}] days/SD, CI excludes 0: "
              f"{ci_ex0}; holdout improved at {n_imp}/{(ho.stage == stage).sum()}")
    print("Decision:", "adds information" if all(ok) else "no added information detected")
    pl = pd.concat(pls)
    pl.to_csv(DATA / "kuroshio_placebo.csv", index=False, float_format="%.4g")
    for stage in ("first", "full"):
        q, real = pl[pl.stage == stage], ho[ho.stage == stage]["diff"].median()
        print(f"exploratory placebo {stage}: share >= 7 improved {np.mean(q.n_improved >= 7):.3f}; "
              f"share with median diff <= real ({real:+.3f}) {np.mean(q.median_diff <= real):.3f}")


if __name__ == "__main__":
    main()
