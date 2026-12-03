"""Algorithm 1 of Sunny, Balakrishnan & Kurths (2023) on the Kyoto Aono record.

Steps, following the paper's Appendix A:
1. Smooth full-bloom DOY with a cubic smoothing spline; take dD/dt from it.
2. Split the record into growth phases. The paper's periods each hold one
   peak of the growth rate; here boundaries are the local minima of |dD/dt|
   (slow-downs and reversals), so each phase holds one peak of |dD/dt|.
3. In each phase fit dD/dt = A0 + r D - (r/K) D^2 (a quadratic in D) and turn
   it into the phase solution D(t) = c0 - h tanh(k (t - T)) (or the tan form
   when the quadratic has no real roots), choosing T by least squares.
4. Repeat for several smoothing scales; check a 1950 cutoff by extrapolating
   the last training phase to 1951-2010.

5. Surrogate check: shuffle DOY across the observed years (destroying any
   time structure) and repeat steps 1-3, to see how well phases and
   quadratics fit pure noise with the same sampling.

Outputs: data/kyoto_algorithm1_surrogates.csv, data/kyoto_algorithm1_phases.csv, data/kyoto_algorithm1_holdout.csv,
data/kyoto_algorithm1_curves.csv. Figures: scripts/plot_kyoto_algorithm1.py.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import make_smoothing_spline
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Smoothing scale P (years): spline penalty lam = (P / 2pi)^4, so P is roughly
# the period at which the spline passes half the variance (unit year spacing).
SCALES = [30, 50, 100, 150]
MIN_PHASE_YEARS = 10
MIN_PHASE_OBS = 5
CUTOFF = 1950
N_SURROGATES = 200
SURROGATE_SCALES = [50, 100]
SEED = 20261203


def load_aono():
    f = pd.read_csv(DATA / "kyoto2010flower.txt", comment="#", sep="\t")
    f["DOY"] = pd.to_numeric(f["DOY"], errors="coerce")
    f = f.dropna(subset=["DOY"]).sort_values("age_CE")
    return f.age_CE.to_numpy(float), f.DOY.to_numpy(float)


def smooth(year, doy, scale):
    lam = (scale / (2 * np.pi)) ** 4
    spl = make_smoothing_spline(year, doy, lam=lam)
    grid = np.arange(year.min(), year.max() + 1)
    return grid, spl(grid), spl.derivative()(grid)


def phase_boundaries(grid, rate):
    """Indices of phase starts: local minima of |dD/dt|, short phases merged."""
    a = np.abs(rate)
    mins = [i for i in range(1, len(a) - 1) if a[i] <= a[i - 1] and a[i] < a[i + 1]]
    edges = [0] + mins + [len(a) - 1]
    while len(edges) > 2:
        lengths = np.diff(edges)
        j = int(np.argmin(lengths))
        if lengths[j] >= MIN_PHASE_YEARS:
            break
        inner = [e for e in (j, j + 1) if 0 < e < len(edges) - 1]
        drop = max(inner, key=lambda e: a[edges[e]])
        edges.pop(drop)
    return edges


def phase_solution(t, a0, a1, a2, T):
    """Solution of dD/dt = a2 D^2 + a1 D + a0 with inflection at T."""
    c0 = -a1 / (2 * a2)
    disc = a1 * a1 - 4 * a2 * a0
    if disc > 0:
        h = np.sqrt(disc) / (2 * abs(a2))
        return c0 - h * np.tanh(a2 * h * (t - T))
    w = np.sqrt(-disc) / (2 * abs(a2)) if disc < 0 else 1e-9
    arg = np.clip(a2 * w * (t - T), -1.5, 1.5)  # stay on one branch of tan
    return c0 + w * np.tan(arg)


def fit_phase(g, D, dD, year, doy):
    a2, a1, a0 = np.polyfit(D, dD, 2)
    pred_rate = np.polyval([a2, a1, a0], D)
    r2_rate = 1 - np.sum((dD - pred_rate) ** 2) / np.sum((dD - dD.mean()) ** 2)
    res = minimize_scalar(lambda T: np.sum((D - phase_solution(g, a0, a1, a2, T)) ** 2),
                          bounds=(g.min() - 300, g.max() + 300), method="bounded")
    T = float(res.x)
    curve = phase_solution(g, a0, a1, a2, T)
    r2_curve = 1 - np.sum((D - curve) ** 2) / np.sum((D - D.mean()) ** 2)
    in_phase = (year >= g.min()) & (year <= g.max())
    raw_curve = phase_solution(year[in_phase], a0, a1, a2, T)
    disc = a1 * a1 - 4 * a2 * a0
    roots = np.sort(np.roots([a2, a1, a0]).real) if disc > 0 else [np.nan, np.nan]
    h = np.sqrt(disc) / (2 * abs(a2)) if disc > 0 else np.nan
    return {
        "a0": a0, "a1": a1, "a2": a2,
        "r": a1, "K": -a1 / a2, "A0": a0,
        "has_equilibria": bool(disc > 0),
        "equilibrium_low_doy": roots[0], "equilibrium_high_doy": roots[1],
        "rate_per_year": abs(a2) * h if disc > 0 else np.nan,
        "T_inflection_year": T,
        "r2_rate_quadratic": r2_rate,
        "r2_curve_vs_smooth": r2_curve,
        "n_obs": int(in_phase.sum()),
        "rmse_raw_phase_curve": float(np.sqrt(np.mean((doy[in_phase] - raw_curve) ** 2))) if in_phase.any() else np.nan,
        "rmse_raw_smooth": float(np.sqrt(np.mean((doy[in_phase] - np.interp(year[in_phase], g, D)) ** 2))) if in_phase.any() else np.nan,
    }, curve


def analyse(year, doy, scale, label):
    grid, D, dD = smooth(year, doy, scale)
    edges = phase_boundaries(grid, dD)
    rows, stitched = [], np.full_like(D, np.nan)
    for p, (s, e) in enumerate(zip(edges[:-1], edges[1:])):
        sl = slice(s, e + 1)
        g = grid[sl]
        n_obs = int(((year >= g.min()) & (year <= g.max())).sum())
        row = {"sample": label, "scale_years": scale, "phase": p + 1,
               "start_year": int(g.min()), "end_year": int(g.max()),
               "peak_rate_year": int(g[np.argmax(np.abs(dD[sl]))]),
               "peak_rate_days_per_century": float(100 * dD[sl][np.argmax(np.abs(dD[sl]))]),
               "mean_smooth_doy": float(D[sl].mean())}
        if n_obs >= MIN_PHASE_OBS and len(g) >= 4:
            fit, curve = fit_phase(g, D[sl], dD[sl], year, doy)
            row.update(fit)
            stitched[sl] = curve
        else:
            row["n_obs"] = n_obs
        rows.append(row)
    curves = pd.DataFrame({"sample": label, "scale_years": scale, "year": grid,
                           "smooth_doy": D, "rate_days_per_year": dD, "phase_solution_doy": stitched})
    return pd.DataFrame(rows), curves


def main():
    year, doy = load_aono()
    phase_tables, curve_tables, holdout = [], [], []
    train = year <= CUTOFF
    test_y, test_d = year[~train], doy[~train]
    for scale in SCALES:
        ph, cv = analyse(year, doy, scale, "full_record")
        phase_tables.append(ph)
        curve_tables.append(cv)

        ph_tr, cv_tr = analyse(year[train], doy[train], scale, f"train_to_{CUTOFF}")
        phase_tables.append(ph_tr)
        curve_tables.append(cv_tr)
        last = ph_tr.iloc[-1]
        pred = phase_solution(test_y, last.a0, last.a1, last.a2, last.T_inflection_year)
        holdout.append({"model": f"last phase, scale {scale} yr", "scale_years": scale,
                        "phase_start": int(last.start_year), "n_test": len(test_y),
                        "rmse_days": float(np.sqrt(np.mean((test_d - pred) ** 2))),
                        "bias_days": float(np.mean(pred - test_d)),
                        "pred_2010_doy": float(phase_solution(np.array([2010.0]), last.a0, last.a1, last.a2,
                                                              last.T_inflection_year)[0])})
        # Smoothed endpoint carried forward: the same spline with no phase model.
        flat = cv_tr.smooth_doy.iloc[-1]
        holdout.append({"model": f"smoothed level at {CUTOFF}, scale {scale} yr", "scale_years": scale,
                        "n_test": len(test_y),
                        "rmse_days": float(np.sqrt(np.mean((test_d - flat) ** 2))),
                        "bias_days": float(flat - test_d.mean()), "pred_2010_doy": float(flat)})

    # Simple baselines on the same test years.
    recent = (year > CUTOFF - 30) & train
    m = doy[recent].mean()
    holdout.append({"model": f"mean {CUTOFF - 29}-{CUTOFF}", "n_test": len(test_y),
                    "rmse_days": float(np.sqrt(np.mean((test_d - m) ** 2))),
                    "bias_days": float(m - test_d.mean()), "pred_2010_doy": float(m)})
    post = (year > 1850) & train
    b = np.polyfit(year[post], doy[post], 1)
    pl = np.polyval(b, test_y)
    holdout.append({"model": f"linear trend 1851-{CUTOFF}", "n_test": len(test_y),
                    "rmse_days": float(np.sqrt(np.mean((test_d - pl) ** 2))),
                    "bias_days": float(np.mean(pl - test_d)),
                    "pred_2010_doy": float(np.polyval(b, 2010))})

    rng = np.random.default_rng(SEED)
    surr = []
    for scale in SURROGATE_SCALES:
        for i in range(N_SURROGATES):
            ph, _ = analyse(year, rng.permutation(doy), scale, "surrogate")
            surr.append({"scale_years": scale, "draw": i, "n_phases": len(ph),
                         "median_r2_rate_quadratic": ph.r2_rate_quadratic.median(),
                         "median_r2_curve_vs_smooth": ph.r2_curve_vs_smooth.median(),
                         "share_with_equilibria": ph.has_equilibria.mean()})
    sd = pd.DataFrame(surr)
    sd.to_csv(DATA / "kyoto_algorithm1_surrogates.csv", index=False, float_format="%.6g")
    print(sd.groupby("scale_years").describe(percentiles=[0.025, 0.5, 0.975]).T.round(3).to_string())

    phases = pd.concat(phase_tables, ignore_index=True)
    phases.to_csv(DATA / "kyoto_algorithm1_phases.csv", index=False, float_format="%.6g")
    pd.concat(curve_tables, ignore_index=True).to_csv(DATA / "kyoto_algorithm1_curves.csv", index=False,
                                                       float_format="%.6g")
    hd = pd.DataFrame(holdout)
    hd.to_csv(DATA / "kyoto_algorithm1_holdout.csv", index=False, float_format="%.6g")

    full = phases[phases["sample"] == "full_record"]
    print(full.groupby("scale_years").agg(n_phases=("phase", "size"),
                                         median_len=("end_year", lambda s: np.nan),
                                         with_equilibria=("has_equilibria", "sum"),
                                         median_r2_rate=("r2_rate_quadratic", "median"),
                                         median_r2_curve=("r2_curve_vs_smooth", "median")))
    for s in SCALES:
        f = full[full.scale_years == s]
        print(s, "boundaries:", f.start_year.iloc[1:].tolist())
    print(hd.round(3).to_string())


if __name__ == "__main__":
    main()
