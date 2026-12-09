"""H66: why does pre-bloom warmth lengthen flowering while warmth during bloom shortens it?

Declared in docs/research_log.md (H66) before running.

Somei-yoshino station-years (both stages Somei), duration = full - first (days).
Temperatures per season (daily means, H62 sources, >= 90% days present):
  T_pre    1 Nov to the day before the station's median first-bloom date
  T_during station median first-bloom date to median full-bloom date
  T_after  4 days starting at the actual first-bloom date (7-day sensitivity)
Per-station OLS with a linear year term; medians over stations with
station-bootstrap CIs and sign tests.

Exploratory (added after the declared result): split T_pre into Dec-Jan
(T_winter) and 1 Feb to the day before median first bloom (T_late), fitted
together with T_after4 and year.

Outputs (data/): duration_mechanism_panel.csv, duration_mechanism_station.csv,
duration_mechanism_summary.csv, duration_mechanism_holdout.csv,
duration_mechanism_split.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chill_threshold_pilot as cp  # noqa: E402
import chill_threshold_full as cf  # noqa: E402

DATA = ROOT / "data"
SEED = 20261210
N_BOOT = 2000
MIN_SEASONS = 20
HOLDOUT = 15
ISLANDS = ("Hachijojima", "Miyakejima", "Tanegashima")


def doy_to_date(season, doy):
    return pd.Timestamp(f"{season}-01-01") + pd.Timedelta(days=int(round(doy)) - 1)


def build_panel():
    first, full = cp.load_bloom("first"), cp.load_bloom("full")
    m = first.merge(full, on=["Site Name", "season"], suffixes=("_1", "_2"))
    m = m[m.taxon_1.str.startswith("Somei") & m.taxon_2.str.startswith("Somei")].copy()
    m["duration"] = (m.bloom_date_2 - m.bloom_date_1).dt.days.astype(float)
    m = m[m.duration > 0]
    series = cp.season_series(cf.load_daily_full())
    med = m.groupby("Site Name")[["D_1", "D_2"]].median()
    rows = []
    for r in m.itertuples(index=False):
        st, s = r[0], r.season
        if (st, s) not in series:
            continue
        t = series[(st, s)]
        f_med, u_med = doy_to_date(s, med.loc[st, "D_1"]), doy_to_date(s, med.loc[st, "D_2"])
        b1 = r.bloom_date_1.normalize()
        row = {"station": st, "season": s, "first_doy": r.D_1, "duration": r.duration,
               "latitude": r.Latitude_1,
               "T_pre": cp.window_mean(t, f"{s - 1}-11-01", f_med - pd.Timedelta(days=1)),
               "T_during": cp.window_mean(t, f_med, u_med),
               "T_after4": cp.window_mean(t, b1, b1 + pd.Timedelta(days=3)),
               "T_after7": cp.window_mean(t, b1, b1 + pd.Timedelta(days=6)),
               "T_winter": cp.window_mean(t, f"{s - 1}-12-01", f"{s}-01-31"),
               "T_late": cp.window_mean(t, f"{s}-02-01", f_med - pd.Timedelta(days=1))}
        rows.append(row)
    p = pd.DataFrame(rows).dropna(subset=["T_pre", "T_during", "T_after4", "T_after7"])
    n = p.groupby("station").size()
    return p[p.station.isin(n[n >= MIN_SEASONS].index)].reset_index(drop=True)


def coef(g, y, xs):
    X = np.column_stack([np.ones(len(g))] + [g[x].to_numpy(float) for x in xs] + [g.season.to_numpy(float) - 1990])
    return np.linalg.lstsq(X, g[y].to_numpy(float), rcond=None)[0][1:1 + len(xs)]


def station_table(p, after):
    rows = []
    for st, g in p.groupby("station"):
        b_pre = coef(g, "duration", ["T_pre"])[0]
        b_both = coef(g, "duration", ["T_pre", after])
        rows.append({"station": st, "n": len(g), "latitude": g.latitude.iloc[0],
                     "mean_duration": g.duration.mean(), "mean_T_pre": g.T_pre.mean(),
                     "T1_pre": b_pre,
                     "T1_during": coef(g, "duration", ["T_during"])[0],
                     "T2_after": coef(g, "duration", [after])[0],
                     "T3_first_on_pre": coef(g, "first_doy", ["T_pre"])[0],
                     "T3_after_on_first": coef(g, after, ["first_doy"])[0],
                     "T4_pre_adjusted": b_both[0], "T4_after_adjusted": b_both[1],
                     "T4_reduction": b_pre - b_both[0]})
    return pd.DataFrame(rows)


def summarise(sl, label, rng):
    out = []
    cols = [c for c in sl.columns if c[:2] in ("T1", "T2", "T3", "T4")]
    boot = np.array([sl[cols].iloc[rng.integers(0, len(sl), len(sl))].median().to_numpy() for _ in range(N_BOOT)])
    for j, c in enumerate(cols):
        v = sl[c].to_numpy()
        out.append({"variant": label, "quantity": c, "n_stations": len(v), "median": float(np.median(v)),
                    "ci_low": np.percentile(boot[:, j], 2.5), "ci_high": np.percentile(boot[:, j], 97.5),
                    "n_positive": int((v > 0).sum()), "n_negative": int((v < 0).sum()),
                    "sign_p": binomtest(int((v > 0).sum()), int((v != 0).sum())).pvalue})
    s = pd.DataFrame(out)
    share = s.set_index("quantity").loc["T4_reduction", "median"] / s.set_index("quantity").loc["T1_pre", "median"]
    s["reduction_share_of_T1_pre"] = np.where(s.quantity == "T4_reduction", share, np.nan)
    return s


def decision(s):
    r = s.set_index("quantity")
    c1 = r.loc["T1_pre", "ci_low"] > 0
    c2 = r.loc["T2_after", "ci_high"] < 0
    c3 = (r.loc["T4_reduction", "reduction_share_of_T1_pre"] >= 0.5) and (r.loc["T4_reduction", "ci_low"] > 0)
    verdict = "supported" if c1 and c2 and c3 else "partly supported" if c1 and c2 else "not supported"
    return f"T1 pre>0: {c1}; T2 after<0: {c2}; T4 reduction>=50% and CI>0: {c3} -> {verdict}"


def holdout(p, after, rng):
    rows = []
    for st, g in p.sort_values("season").groupby("station"):
        tr, te = g.iloc[:-HOLDOUT], g.iloc[-HOLDOUT:]
        if len(tr) < 10:
            continue
        res = {}
        for name, xs in (("year_only", []), ("year_T_pre_T_after", ["T_pre", after])):
            X = lambda d: np.column_stack([np.ones(len(d))] + [d[x].to_numpy(float) for x in xs] +  # noqa: E731
                                          [d.season.to_numpy(float) - 1990])
            b = np.linalg.lstsq(X(tr), tr.duration.to_numpy(float), rcond=None)[0]
            res[name] = float(np.sqrt(np.mean((te.duration.to_numpy(float) - X(te) @ b) ** 2)))
        rows.append({"station": st, **res, "diff": res["year_T_pre_T_after"] - res["year_only"]})
    h = pd.DataFrame(rows)
    boot = [h["diff"].iloc[rng.integers(0, len(h), len(h))].median() for _ in range(N_BOOT)]
    return h, {"n_stations": len(h), "median_rmse_year_only": h.year_only.median(),
               "median_rmse_with_temps": h.year_T_pre_T_after.median(), "median_diff": h["diff"].median(),
               "ci_low": np.percentile(boot, 2.5), "ci_high": np.percentile(boot, 97.5),
               "n_improved": int((h["diff"] < 0).sum())}


def explore_split(p, rng):
    """Exploratory: which part of the pre-bloom period carries the lengthening?"""
    d = p.dropna(subset=["T_winter", "T_late"])
    rows = []
    for st, g in d.groupby("station"):
        b = coef(g, "duration", ["T_winter", "T_late", "T_after4"])
        rows.append({"station": st, "n": len(g), "mean_T_winter": g.T_winter.mean(), "latitude": g.latitude.iloc[0],
                     "b_winter": b[0], "b_late": b[1], "b_after": b[2]})
    sp = pd.DataFrame(rows)
    sp["group"] = np.where(sp.mean_T_winter >= cp.WARM_STATION_TW, "warm",
                           np.where(sp.mean_T_winter < cp.COLD_STATION_TW, "cold", "middle"))
    for c in ("b_winter", "b_late", "b_after"):
        bs = [sp[c].iloc[rng.integers(0, len(sp), len(sp))].median() for _ in range(N_BOOT)]
        print(f"{c}: median {sp[c].median():.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}], "
              f"positive {(sp[c] > 0).sum()}/{len(sp)}")
    print(sp.groupby("group")[["b_winter", "b_late"]].median().round(3).to_string())
    return sp


def main():
    rng = np.random.default_rng(SEED)
    p = build_panel()
    p.to_csv(DATA / "duration_mechanism_panel.csv", index=False, float_format="%.4g")
    print(f"{p.station.nunique()} stations, {len(p)} seasons, median duration {p.duration.median():g} days")
    sts, sums, hos = [], [], []
    for label, after, drop in (("primary_after4", "T_after4", ()), ("after7", "T_after7", ()),
                               ("no_islands", "T_after4", ISLANDS)):
        d = p[~p.station.isin(drop)]
        sl = station_table(d, after)
        sl["variant"] = label
        s = summarise(sl, label, rng)
        h, hs = holdout(d, after, rng)
        sts.append(sl), sums.append(s), hos.append({"variant": label, **hs})
        print(f"\n{label}:")
        print(s.drop(columns="variant").round(3).to_string(index=False))
        print(decision(s))
        print("holdout:", {k: round(v, 3) for k, v in hs.items()})
    pd.concat(sts).to_csv(DATA / "duration_mechanism_station.csv", index=False, float_format="%.4g")
    pd.concat(sums).to_csv(DATA / "duration_mechanism_summary.csv", index=False, float_format="%.4g")
    pd.DataFrame(hos).to_csv(DATA / "duration_mechanism_holdout.csv", index=False, float_format="%.4g")
    print("\nexploratory split:")
    explore_split(p, rng).to_csv(DATA / "duration_mechanism_split.csv", index=False, float_format="%.4g")


if __name__ == "__main__":
    main()
