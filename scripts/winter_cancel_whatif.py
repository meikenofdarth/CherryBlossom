"""H65: is winter warming cancelling spring warming, and what-if warming maps.

Declared in docs/research_log.md (H65) before running.

Panel: the H62 full-network Somei-yoshino panel (primary variant).
Models, pooled with station intercepts, fitted by within-station demeaning:
  M0: D ~ F
  M2: D ~ F + Tw + max(0, Tw - theta), theta on the 4-10 C grid.
A1: per-station linear trend (days/decade) of M0 and M2 residuals; group
    medians (warm: mean Tw >= 7 C, cold: < 3 C) with station-bootstrap CIs.
A2: per-station trend split into spring (beta_F * trend F) and winter
    (trend of beta_1 Tw + beta_2 hinge) parts.
A-desc: share of seasons with Tw above theta in 1953-1987 and 1988-2024.
B:  uniform shift of all daily temperatures by Delta; predicted mean change in
    bloom date under M2 and M0, with bootstrap CIs and an extrapolation flag.

Outputs (data/): winter_cancel_station.csv, winter_cancel_summary.csv,
winter_whatif_station.csv, winter_cancel_fits.csv.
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
SEED = 20261209
N_BOOT = 2000
DELTAS = np.array([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
SPLIT_YEAR = 1988
ISLANDS = ("Hachijojima", "Miyakejima", "Tanegashima")
GRID = cp.THETA_GRID


def slope(x, y):
    x = x - x.mean()
    return float(x @ (y - y.mean()) / (x @ x))


def station_stats(df):
    """Per station: cross-products (cf), trends of D, F, Tw, hinge(theta), and mean hinge shifts."""
    cps = cf.hinge_crossproducts(df, False)  # columns [F, Tw, hinge]
    st = {}
    for s, g in df.groupby("station"):
        dec = g.season.to_numpy() / 10.0
        tw, F, D = g.Tw.to_numpy(), g.F.to_numpy(), g.D.to_numpy()
        H = np.maximum(0, tw[None, :] - GRID[:, None])                     # theta x seasons
        Hs = np.maximum(0, tw[None, None, :] + DELTAS[None, :, None] - GRID[:, None, None])
        st[s] = {"tr_D": slope(dec, D), "tr_F": slope(dec, F), "tr_Tw": slope(dec, tw),
                 "tr_H": np.array([slope(dec, h) for h in H]),
                 "dH": (Hs - H[:, None, :]).mean(axis=2),                    # theta x delta
                 "mean_Tw": tw.mean(), "n": len(g), "latitude": g.Latitude.iloc[0],
                 "tw": tw, "season": g.season.to_numpy()}
    return cps, st


def fit(cps, picks):
    """Pooled M2 (best theta) and M0 from summed within-station cross-products."""
    best = None
    for k in range(len(GRID)):
        XtX = sum(cps[s][k][0] for s in picks)
        Xty = sum(cps[s][k][1] for s in picks)
        yty = sum(cps[s][k][2] for s in picks)
        b = np.linalg.lstsq(XtX, Xty, rcond=None)[0]
        sse = yty - 2 * b @ Xty + b @ XtX @ b
        if best is None or sse < best[0] - 1e-9:
            best = (sse, k, b, XtX, Xty)
    _, k, b, XtX, Xty = best
    bF0 = Xty[0] / XtX[0, 0]  # M0: F only (F column is the same at every theta)
    return k, b, bF0


def per_station(st, stations, k, b, bF0):
    bF, b1, b2 = b
    rows = {}
    for s in stations:
        a = st[s]
        spring = bF * a["tr_F"]
        winter = b1 * a["tr_Tw"] + b2 * a["tr_H"][k]
        rows[s] = {"trend_obs": a["tr_D"], "spring_part": spring, "winter_part": winter,
                   "resid_M0": a["tr_D"] - bF0 * a["tr_F"], "resid_M2": a["tr_D"] - spring - winter,
                   "whatif_M2": (bF + b1) * DELTAS + b2 * a["dH"][k], "whatif_M0": bF0 * DELTAS}
    return rows


def groups(st, stations):
    w = [s for s in stations if st[s]["mean_Tw"] >= cp.WARM_STATION_TW]
    c = [s for s in stations if st[s]["mean_Tw"] < cp.COLD_STATION_TW]
    return w, c


def analyse(df, stage, variant, rng):
    cps, st = station_stats(df)
    stations = sorted(st)
    k, b, bF0 = fit(cps, stations)
    est = per_station(st, stations, k, b, bF0)
    warm, cold = groups(st, stations)

    def stats(rows, picks):
        w, c = groups(st, picks)
        out = {}
        for key in ("resid_M0", "resid_M2", "trend_obs", "spring_part", "winter_part"):
            mw = np.median([rows[s][key] for s in w]) if w else np.nan
            mc = np.median([rows[s][key] for s in c]) if c else np.nan
            out[(key, "warm")], out[(key, "cold")], out[(key, "warm_minus_cold")] = mw, mc, mw - mc
        return out

    point = stats(est, stations)
    boot_stats, boot_whatif = [], {s: ([], []) for s in stations}
    for _ in range(N_BOOT):
        pick = rng.choice(stations, len(stations), replace=True)
        kb, bb, bF0b = fit(cps, pick)
        rows = per_station(st, stations, kb, bb, bF0b)
        boot_stats.append(stats(rows, list(pick)))
        for s in stations:
            boot_whatif[s][0].append(rows[s]["whatif_M2"])
            boot_whatif[s][1].append(rows[s]["whatif_M0"])

    summ = []
    for key, val in point.items():
        bs = np.array([d[key] for d in boot_stats], float)
        summ.append({"stage": stage, "variant": variant, "quantity": key[0], "group": key[1], "median": val,
                     "ci_low": np.nanpercentile(bs, 2.5), "ci_high": np.nanpercentile(bs, 97.5),
                     "n_warm": len(warm), "n_cold": len(cold)})

    tw_max = df.Tw.max()
    st_rows, wi_rows = [], []
    for s in stations:
        a, e = st[s], est[s]
        early, late = a["season"] < SPLIT_YEAR, a["season"] >= SPLIT_YEAR
        st_rows.append({"stage": stage, "variant": variant, "station": s, "n": a["n"], "mean_Tw": a["mean_Tw"],
                        "latitude": a["latitude"],
                        "group": "warm" if s in warm else "cold" if s in cold else "middle",
                        "share_above_theta_early": float(np.mean(a["tw"][early] > GRID[k])) if early.any() else np.nan,
                        "share_above_theta_late": float(np.mean(a["tw"][late] > GRID[k])) if late.any() else np.nan,
                        "n_early": int(early.sum()), "n_late": int(late.sum()),
                        **{c: e[c] for c in ("trend_obs", "spring_part", "winter_part", "resid_M0", "resid_M2")}})
        m2 = np.array(boot_whatif[s][0])
        m0 = np.array(boot_whatif[s][1])
        for j, d in enumerate(DELTAS):
            wi_rows.append({"stage": stage, "variant": variant, "station": s, "mean_Tw": a["mean_Tw"],
                            "latitude": a["latitude"], "delta": d,
                            "M2_change": e["whatif_M2"][j], "M2_lo": np.percentile(m2[:, j], 2.5),
                            "M2_hi": np.percentile(m2[:, j], 97.5),
                            "M0_change": e["whatif_M0"][j], "M0_lo": np.percentile(m0[:, j], 2.5),
                            "M0_hi": np.percentile(m0[:, j], 97.5),
                            "share_beyond_observed_Tw": float(np.mean(a["tw"] + d > tw_max))})
    fitrow = {"stage": stage, "variant": variant, "n_stations": len(stations), "n_seasons": len(df),
              "theta": GRID[k], "beta_F": b[0], "beta_Tw_below": b[1], "beta_Tw_above": b[1] + b[2],
              "beta_F_M0": bF0, "network_max_Tw": tw_max}
    return pd.DataFrame(st_rows), pd.DataFrame(summ), pd.DataFrame(wi_rows), fitrow


def decision(summ):
    out = []
    for v, g in summ.groupby("variant"):
        ok = {}
        for stage, h in g.groupby("stage"):
            r = h.set_index(["quantity", "group"])
            warm_pos = r.loc[("resid_M0", "warm"), "ci_low"] > 0
            diff_pos = r.loc[("resid_M0", "warm_minus_cold"), "ci_low"] > 0
            closer = abs(r.loc[("resid_M2", "warm"), "median"]) < abs(r.loc[("resid_M0", "warm"), "median"])
            ok[stage] = bool(warm_pos and diff_pos and closer)
            out.append(f"{v}/{stage}: warm resid_M0 CI>0={warm_pos}, warm-cold CI>0={diff_pos}, M2 closer to 0={closer}")
        n = sum(ok.values())
        out.append(f"{v}: " + ("cancelling detected" if n == 2 else "partial" if n == 1 else "not detected"))
    return out


def main():
    cp.load_daily = cf.load_daily_full
    rng = np.random.default_rng(SEED)
    lon = (pd.read_csv(DATA / "station_year_phenology.csv", usecols=["Site Name", "Longitude"])
           .dropna().drop_duplicates("Site Name").set_index("Site Name").Longitude)
    sts, sums, wis, fits = [], [], [], []
    for stage in ("first", "full"):
        panel, series = cp.build_panel(stage, 12)
        df = cp.add_forcing(panel, series, panel.groupby("station").D.mean()).dropna(subset=["F"])
        for variant, drop in (("primary", ()), ("no_islands", ISLANDS)):
            d = df[~df.station.isin(drop)].reset_index(drop=True)
            a, b, c, f = analyse(d, stage, variant, rng)
            sts.append(a), sums.append(b), wis.append(c), fits.append(f)
            print(f"{stage}/{variant}: {d.station.nunique()} stations, {len(d)} seasons; "
                  f"theta={f['theta']}, bF={f['beta_F']:.2f}, below={f['beta_Tw_below']:.2f}, "
                  f"above={f['beta_Tw_above']:.2f}, bF(M0)={f['beta_F_M0']:.2f}", flush=True)
    st = pd.concat(sts)
    st["longitude"] = st.station.map(lon)
    wi = pd.concat(wis)
    wi["longitude"] = wi.station.map(lon)
    summ = pd.concat(sums)
    st.to_csv(DATA / "winter_cancel_station.csv", index=False, float_format="%.5g")
    summ.to_csv(DATA / "winter_cancel_summary.csv", index=False, float_format="%.4g")
    wi.to_csv(DATA / "winter_whatif_station.csv", index=False, float_format="%.4g")
    pd.DataFrame(fits).to_csv(DATA / "winter_cancel_fits.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(summ.round(3).to_string(index=False))
    print("\n".join(decision(summ)))
    w = wi[wi.variant == "primary"]
    print(w.groupby(["stage", "delta"]).apply(lambda g: pd.Series({
        "n_later_CI": int((g.M2_lo > 0).sum()), "n_earlier_CI": int((g.M2_hi < 0).sum()),
        "median_M2": g.M2_change.median(), "median_M0": g.M0_change.median(),
        "max_extrap_share": g.share_beyond_observed_Tw.max()}), include_groups=False).round(2).to_string())


if __name__ == "__main__":
    main()
