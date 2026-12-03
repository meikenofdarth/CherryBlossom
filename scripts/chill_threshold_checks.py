"""Exploratory checks E1/E2 on the full-network chill-threshold result.

Declared in docs/chill_threshold_study_plan.md before running.
E1: drop the three subtropical island stations.
E2: replace the linear forcing term with a cubic in Fc = F - 10 C, in M0-M2
    and in the per-station slopes.

Everything else is the full-network analysis (scripts/chill_threshold_full.py).
`--self-test` checks that with no extra forcing terms the generalised code
reproduces data/chill_full_switch.csv for first/primary.

Outputs (data/): chill_checks_switch.csv, chill_checks_summary.csv,
chill_checks_station_slopes.csv, chill_checks_scores.csv.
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
ISLANDS = ("Hachijojima", "Miyakejima", "Tanegashima")
F_CENTRE = 10.0
EXTRA_F = 0  # number of extra forcing powers (2 -> Fc^2, Fc^3)
_design_orig = cp.design


def forcing_cols(F):
    fc = np.asarray(F, float) - F_CENTRE
    return [fc ** k for k in range(2, 2 + EXTRA_F)]


def design_x(df, kind, theta=None, year=False, stations=None):
    """cp.design with extra forcing powers placed right after F (hinge terms stay last before year)."""
    X = _design_orig(df, kind, theta, year, stations)
    if not EXTRA_F:
        return X
    n_st = len(stations if stations is not None else df.station.unique())
    extra = np.column_stack(forcing_cols(df.F))
    return np.column_stack([X[:, :n_st + 1], extra, X[:, n_st + 1:]])


def station_slopes_x(panel, series, year=False):
    mean_doy = panel.groupby("station").D.mean()
    df = cp.add_forcing(panel, series, mean_doy).dropna(subset=["F"])
    rows = []
    for st, g in df.groupby("station"):
        cols = [np.ones(len(g)), g.F] + forcing_cols(g.F) + [g.Tw]
        X = np.column_stack(cols)
        b, *_ = np.linalg.lstsq(X, g.D, rcond=None)
        resid = g.D - X @ b
        s2 = np.sum(resid ** 2) / (len(g) - X.shape[1])
        se = np.sqrt(np.diag(s2 * np.linalg.pinv(X.T @ X)))
        k = X.shape[1] - 1
        rows.append({"station": st, "n": len(g), "mean_Tw": g.Tw.mean(), "latitude": g.Latitude.iloc[0],
                     "beta_F": b[1], "beta_W": b[k], "se_W": se[k]})
    return pd.DataFrame(rows), df


def hinge_crossproducts_x(df, year):
    out = {}
    for st, g in df.groupby("station"):
        y = g.D.to_numpy() - g.D.mean()
        mats = []
        for th in cp.THETA_GRID:
            cols = [g.Tw.to_numpy(), np.maximum(0, g.Tw.to_numpy() - th), g.F.to_numpy()] + forcing_cols(g.F)
            X = np.column_stack(cols)
            X = X - X.mean(axis=0)
            mats.append((X.T @ X, X.T @ y, y @ y))
        out[st] = mats
    return out


def hinge_x(cps, picks):
    """Same as cf.hinge_from_crossproducts but with Tw, hinge in columns 0 and 1."""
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
    b1, b2 = b[0], b[1]
    return (th if b1 <= 0 < b1 + b2 else np.nan), th, b1, b2


def switch_points_x(panel, series, stage, variant):
    sl, df = station_slopes_x(panel, series)
    x1, b = cp.s1_crossing(sl)
    cps = hinge_crossproducts_x(df, False)
    st = sl.station.to_numpy()
    x2, th, b1, b2 = hinge_x(cps, st)
    boot1, boot2 = [], []
    for _ in range(cp.N_BOOT):
        pick = cp.RNG.choice(st, len(st), replace=True)
        boot1.append(cp.s1_crossing(sl.set_index("station").loc[pick].reset_index())[0])
        boot2.append(hinge_x(cps, pick)[0])
    boot1, boot2 = np.array(boot1), np.array(boot2)
    sl["stage"], sl["variant"] = stage, variant
    res = [{"stage": stage, "variant": variant, "estimate": "S1 spatial crossing", "value_c": x1,
            "ci_low": np.nanpercentile(boot1, 2.5), "ci_high": np.nanpercentile(boot1, 97.5),
            "share_boot_defined": float(np.mean(~np.isnan(boot1))),
            "detail": f"beta_W = {b[0]:.3f} + {b[1]:.3f} * meanTw"},
           {"stage": stage, "variant": variant, "estimate": "S2 pooled hinge", "value_c": x2,
            "ci_low": np.nanpercentile(boot2, 2.5), "ci_high": np.nanpercentile(boot2, 97.5),
            "share_boot_defined": float(np.mean(~np.isnan(boot2))),
            "detail": f"theta={th:.2f}, slope below={b1:.3f}, above={b1 + b2:.3f} d/C"}]
    return pd.DataFrame(res), sl


def run(variants):
    global EXTRA_F
    cp.load_daily = cf.load_daily_full
    cp.design = design_x
    cache, scores, slopes, switches, panels = {}, [], [], [], []
    for stage, variant, drop, extra in variants:
        EXTRA_F = extra
        if stage not in cache:
            cache[stage] = cp.build_panel(stage, 12)
        panel, series = cache[stage]
        panel = panel[~panel.station.isin(drop)].reset_index(drop=True)
        panels.append(panel.assign(stage=stage, variant=variant))
        print(f"{stage}/{variant}: {panel.station.nunique()} stations, {len(panel)} seasons", flush=True)
        scores.append(cp.run_validation(panel, series, variant, stage))
        sw, sl = switch_points_x(panel, series, stage, variant)
        switches.append(sw)
        slopes.append(sl)
        print(sw[["estimate", "value_c", "ci_low", "ci_high", "detail"]].round(3).to_string(), flush=True)
    return pd.concat(scores), pd.concat(slopes), pd.concat(switches), pd.concat(panels)


def main():
    variants = [("first", "E1_no_islands", ISLANDS, 0), ("full", "E1_no_islands", ISLANDS, 0),
                ("first", "E2_cubic_forcing", (), 2), ("full", "E2_cubic_forcing", (), 2)]
    sc, sl, sw, pan = run(variants)
    sc.to_csv(DATA / "chill_checks_scores.csv", index=False, float_format="%.5g")
    sl.to_csv(DATA / "chill_checks_station_slopes.csv", index=False, float_format="%.5g")
    sw.to_csv(DATA / "chill_checks_switch.csv", index=False, float_format="%.5g")
    sm = cf.summarise(sc, pan)
    sm.to_csv(DATA / "chill_checks_summary.csv", index=False, float_format="%.4g")
    print(sm[(sm.split == "warm20") & (sm.group != "all")].round(2).to_string(index=False))
    for v in ("E1_no_islands", "E2_cubic_forcing"):
        s = sl[(sl.variant == v) & (sl.stage == "first")]
        w, c = s[s.mean_Tw >= 7], s[s.mean_Tw < 3]
        print(f"{v}: beta_W>0 at {(w.beta_W > 0).sum()}/{len(w)} warm; <=0 at {(c.beta_W <= 0).sum()}/{len(c)} cold")


def self_test():
    _, _, sw, _ = run([("first", "primary", (), 0)])
    old = pd.read_csv(DATA / "chill_full_switch.csv")
    old = old[(old.stage == "first") & (old.variant == "primary")].reset_index(drop=True)
    cols = ["value_c", "ci_low", "ci_high"]
    print("max abs diff vs chill_full_switch.csv:", float((old[cols] - sw.reset_index(drop=True)[cols]).abs().max().max()))


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
