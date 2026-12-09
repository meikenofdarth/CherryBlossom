"""Are there regular cycles in the Kyoto 1,200-year record? (research log H64)

Lomb-Scargle periodogram of Aono full-bloom DOY, compared with two nulls:
  N1 white: DOY shuffled across the observed years;
  N2 red:   AR(1) on an annual grid (lag-1 from consecutive-year pairs),
            variance matched, sampled at the observed years.
  N3 power-law (exploratory, added after the declared result): noise with
            spectrum ~ f^-beta, beta fitted to the observed periodogram,
            so that slow century-scale variability is part of the null.
Pointwise 95/99% bands plus a global max-power test over all periods.
Exploratory: the 812-1829 peak period refitted as a sinusoid in each half.

Windows: primary 812-1829 (mean removed); secondary 812-2010 with a hinge
trend removed (flat before 1830, linear after).

Outputs: data/kyoto_spectrum_cycles.csv (spectrum and bands),
data/kyoto_spectrum_cycles_summary.csv (peaks and global p-values),
data/kyoto_spectrum_cycles_halves.csv (exploratory half-record check).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import lombscargle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from kyoto_algorithm1_phases import load_aono  # noqa: E402

DATA = ROOT / "data"
PERIODS = np.geomspace(20, 500, 400)
OMEGA = 2 * np.pi / PERIODS
N_SURR = 2000
SEED = 20261209
HINGE = 1830


def power(t, x):
    x = x - x.mean()
    return lombscargle(t, x, OMEGA, normalize=True)


def lag1(t, x):
    m = np.isin(t + 1, t)
    a = x[m]
    b = x[np.searchsorted(t, t[m] + 1)]
    return float(np.corrcoef(a, b)[0, 1]), int(m.sum())


def ar1_sample(rng, t, rho, sd):
    n = int(t.max() - t.min()) + 1
    e = rng.normal(0, sd * np.sqrt(1 - rho ** 2), n)
    z = np.empty(n)
    z[0] = rng.normal(0, sd)
    for i in range(1, n):
        z[i] = rho * z[i - 1] + e[i]
    return z[(t - t.min()).astype(int)]


def powerlaw_sample(rng, t, beta, sd):
    n = int(t.max() - t.min()) + 1
    fr = np.fft.rfftfreq(n)
    amp = np.zeros_like(fr)
    amp[1:] = fr[1:] ** (-beta / 2)
    z = np.fft.irfft(amp * np.exp(2j * np.pi * rng.random(len(fr))), n)
    s = z[(t - t.min()).astype(int)]
    return (s - s.mean()) / s.std() * sd


def window(year, doy, name):
    if name == "primary_812_1829":
        m = year < HINGE
        t, x = year[m], doy[m]
        return t, x - x.mean()
    X = np.column_stack([np.ones_like(year), np.maximum(0, year - HINGE)])
    b, *_ = np.linalg.lstsq(X, doy, rcond=None)
    return year, doy - X @ b


def run(year, doy, name, rng):
    t, x = window(year, doy, name)
    obs = power(t, x)
    rho, npairs = lag1(t, x)
    rho_used = max(rho, 0.0)
    sd = x.std()
    beta = -np.polyfit(np.log(1 / PERIODS), np.log(obs), 1)[0]
    nulls = {"N1_white": lambda: rng.permutation(x),
             "N2_red": lambda: ar1_sample(rng, t, rho_used, sd),
             "N3_powerlaw": lambda: powerlaw_sample(rng, t, beta, sd)}
    spec = pd.DataFrame({"window": name, "period": PERIODS, "power": obs})
    rows = []
    for nn, draw in nulls.items():
        S = np.array([power(t, draw()) for _ in range(N_SURR)])
        spec[f"{nn}_p95"] = np.percentile(S, 95, axis=0)
        spec[f"{nn}_p99"] = np.percentile(S, 99, axis=0)
        smax = S.max(axis=1)
        k = int(np.argmax(obs))
        above95 = PERIODS[obs > spec[f"{nn}_p95"].to_numpy()]
        rows.append({"window": name, "null": nn, "declared": nn != "N3_powerlaw",
                     "beta": beta if nn == "N3_powerlaw" else np.nan, "n_dates": len(t), "lag1": rho, "lag1_pairs": npairs,
                     "peak_period": PERIODS[k], "peak_power": obs[k],
                     "global_p": float((np.sum(smax >= obs[k]) + 1) / (N_SURR + 1)),
                     "global_95_threshold": float(np.percentile(smax, 95)),
                     "share_periods_above_pointwise95": float(np.mean(obs > spec[f"{nn}_p95"])),
                     "pointwise95_ranges": ranges(above95)})
    return spec, rows


def halves(year, doy):
    """Exploratory: amplitude and timing of the primary peak period in each half."""
    t, x = window(year, doy, "primary_812_1829")
    period = PERIODS[int(np.argmax(power(t, x)))]
    rows = []
    for lo, hi in [(812, 1320), (1320, HINGE), (812, HINGE)]:
        m = (t >= lo) & (t < hi)
        tt, xx = t[m], x[m] - x[m].mean()
        X = np.column_stack([np.ones_like(tt), np.cos(2 * np.pi * tt / period), np.sin(2 * np.pi * tt / period)])
        b, *_ = np.linalg.lstsq(X, xx, rcond=None)
        ph = np.arctan2(b[2], b[1])
        first_max = lo + ((ph / (2 * np.pi)) * period - lo) % period
        own = power(tt, xx)
        rows.append({"from": lo, "to": hi - 1, "n_dates": len(tt), "period": period,
                     "amplitude_days": float(np.hypot(b[1], b[2])), "sd_days": float(xx.std()),
                     "first_late_max": float(first_max), "own_peak_period": PERIODS[int(np.argmax(own))]})
    return pd.DataFrame(rows)


def ranges(p):
    """Collapse periods above the band into readable ranges."""
    if len(p) == 0:
        return ""
    idx = np.searchsorted(PERIODS, p)
    out, start = [], idx[0]
    for a, b in zip(idx[:-1], idx[1:]):
        if b != a + 1:
            out.append((start, a))
            start = b
    out.append((start, idx[-1]))
    return "; ".join(f"{PERIODS[a]:.0f}-{PERIODS[b]:.0f}" for a, b in out)


def main():
    year, doy = load_aono()
    rng = np.random.default_rng(SEED)
    specs, rows = [], []
    for name in ("primary_812_1829", "secondary_812_2010_hinge"):
        s, r = run(year, doy, name, rng)
        specs.append(s)
        rows += r
    pd.concat(specs).to_csv(DATA / "kyoto_spectrum_cycles.csv", index=False, float_format="%.5g")
    sm = pd.DataFrame(rows)
    sm.to_csv(DATA / "kyoto_spectrum_cycles_summary.csv", index=False, float_format="%.4g")
    hv = halves(year, doy)
    hv.to_csv(DATA / "kyoto_spectrum_cycles_halves.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 220)
    print(sm.drop(columns="pointwise95_ranges").round(4).to_string(index=False))
    print(hv.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
