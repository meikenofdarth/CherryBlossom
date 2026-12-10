"""Phasewise tanh solution versus a linear trend on later station years (H46).

Fits D = c0 + c * tanh(a * (u - T)), u = (year - 1990) / 10, to each
Somei-yoshino station's first- and full-bloom dates through 1990 and scores
both it and a straight-line trend on 1991 onward (at least 25 training and 10
test years). The tanh is fitted with 18 starts and bounds c0 in [0, 220],
c in [-100, 100], a in [0.005, 8] per decade, T in [-15, 8] decades.

A second pass refits with the steepness capped at 1 and 2 per decade.

Writes data/paper_nld_tanh_holdout_scores.csv, _summary.csv and
_cap_sensitivity.csv; scripts/plot_piecewise_results.py draws Figure 8 from
them. This analysis was first run as two inline commands on 2026-12-01; this
file restores that code unchanged so the results can be rebuilt.
"""
import os

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def curve(p, x):
    return p[0] + p[1] * np.tanh(p[2] * (x - p[3]))


def load():
    phen = pd.read_csv('data/station_year_phenology.csv')
    aud = pd.read_csv('data/station_year_species_audit.csv')
    phen['Year'] = phen.Year.astype(int)
    aud.Year = aud.Year.astype(int)
    return phen, aud


def panel_for(phen, aud, stage):
    col = stage + '_DOY'
    tax = stage + '_Bloom_Assigned_Target_Taxon'
    panel = phen[['Site Name', 'Year', col]].merge(aud[['Site Name', 'Year', tax]], on=['Site Name', 'Year'])
    return col, panel[(panel[tax] == 'Somei-yoshino') & panel[col].notna()]


def main_fit(phen, aud):
    rng = np.random.default_rng(20261201)
    detail, summaries = [], []
    for stage in ['First', 'Full']:
        col, panel = panel_for(phen, aud, stage)
        rows = []
        for site, g in panel.groupby('Site Name'):
            tr = g[g.Year <= 1990].sort_values('Year')
            te = g[g.Year > 1990].sort_values('Year')
            if len(tr) < 25 or len(te) < 10:
                continue
            years = tr.Year.to_numpy(float)
            u = (years - 1990) / 10
            y = tr[col].to_numpy(float)
            best = None
            for mid0 in np.linspace(u.min(), u.max(), 3):
                for a0 in [.1, .6, 2.]:
                    for amp in [-max(np.ptp(y) / 2, 1), max(np.ptp(y) / 2, 1)]:
                        fit = least_squares(lambda p: curve(p, u) - y, [np.median(y), amp, a0, mid0],
                                            bounds=([0, -100, .005, -15], [220, 100, 8, 8]), max_nfev=800)
                        ss = float(fit.fun @ fit.fun)
                        if best is None or ss < best[0]:
                            best = (ss, fit.x)
            b1, b0 = np.polyfit(years, y, 1)
            ty = te.Year.to_numpy(float)
            obs = te[col].to_numpy(float)
            er_lin = obs - (b0 + b1 * ty)
            er_tanh = obs - curve(best[1], (ty - 1990) / 10)
            rmse_lin = float(np.sqrt(np.mean(er_lin ** 2)))
            rmse_tanh = float(np.sqrt(np.mean(er_tanh ** 2)))
            p = best[1]
            rows.append({'Stage': stage, 'Site_Name': site, 'Training_Years': len(tr), 'Test_Years': len(te),
                         'Linear_RMSE_Days': rmse_lin, 'Tanh_RMSE_Days': rmse_tanh,
                         'Tanh_Minus_Linear_RMSE': rmse_tanh - rmse_lin, 'Tanh_c0_DOY': p[0], 'Tanh_c_DOY': p[1],
                         'Tanh_a_per_decade': p[2], 'Tanh_midpoint_year': 1990 + 10 * p[3],
                         'Tanh_a_at_upper_bound': p[2] >= 7.999})
        d = pd.DataFrame(rows)
        diff = d.Tanh_Minus_Linear_RMSE.to_numpy()
        boot = np.median(rng.choice(diff, (10000, len(diff)), replace=True), axis=1)
        summaries.append({'Stage': stage, 'Eligible_Stations': len(d), 'Test_Station_Years': int(d.Test_Years.sum()),
                          'Median_Training_Years': int(d.Training_Years.median()),
                          'Median_Test_Years': int(d.Test_Years.median()),
                          'Median_Linear_RMSE_Days': d.Linear_RMSE_Days.median(),
                          'Median_Tanh_RMSE_Days': d.Tanh_RMSE_Days.median(),
                          'Median_Paired_Difference_Tanh_Minus_Linear': np.median(diff),
                          'Site_Bootstrap_95_Lower': np.quantile(boot, .025),
                          'Site_Bootstrap_95_Upper': np.quantile(boot, .975),
                          'Tanh_Wins': int((diff < 0).sum()),
                          'Tanh_Steepness_At_Upper_Bound': int(d.Tanh_a_at_upper_bound.sum()),
                          'Bootstrap_N': 10000, 'Bootstrap_Seed': 20261201})
        detail.extend(rows)
    pd.DataFrame(detail).to_csv('data/paper_nld_tanh_holdout_scores.csv', index=False, float_format='%.6f')
    pd.DataFrame(summaries).to_csv('data/paper_nld_tanh_holdout_summary.csv', index=False, float_format='%.6f')
    print(pd.DataFrame(summaries).to_string(index=False))


def cap_sensitivity(phen, aud):
    base = pd.read_csv('data/paper_nld_tanh_holdout_scores.csv')
    out = []
    rng = np.random.default_rng(20261202)
    for cap in [1., 2.]:
        for stage in ['First', 'Full']:
            col, panel = panel_for(phen, aud, stage)
            prior = base[base.Stage == stage].set_index('Site_Name')
            rows = []
            for site, g in panel.groupby('Site Name'):
                tr = g[g.Year <= 1990].sort_values('Year')
                te = g[g.Year > 1990].sort_values('Year')
                if len(tr) < 25 or len(te) < 10:
                    continue
                y = tr[col].to_numpy(float)
                u = (tr.Year.to_numpy(float) - 1990) / 10
                old = prior.loc[site]
                c0 = float(old.Tanh_c0_DOY)
                c = float(old.Tanh_c_DOY)
                mid = (float(old.Tanh_midpoint_year) - 1990) / 10
                starts = [[c0, c, min(cap * .9, max(.005, float(old.Tanh_a_per_decade))), mid]]
                for m in np.linspace(u.min(), u.max(), 3):
                    for sg in [-1, 1]:
                        starts.append([np.median(y), sg * max(np.ptp(y) / 2, 1), cap * .5, m])
                best = None
                for p0 in starts:
                    z = least_squares(lambda p: curve(p, u) - y, p0, bounds=([0, -100, .005, -15], [220, 100, cap, 8]),
                                      max_nfev=500)
                    ss = float(z.fun @ z.fun)
                    if best is None or ss < best[0]:
                        best = (ss, z.x)
                obs = te[col].to_numpy(float)
                tt = te.Year.to_numpy(float)
                er = obs - curve(best[1], (tt - 1990) / 10)
                rows.append((site, float(np.sqrt(np.mean(er ** 2)))))
            d = pd.DataFrame(rows, columns=['site', 'tanh_rmse']).merge(
                base[base.Stage == stage][['Site_Name', 'Linear_RMSE_Days']], left_on='site', right_on='Site_Name')
            delta = d.tanh_rmse - d.Linear_RMSE_Days
            boot = np.median(rng.choice(delta.to_numpy(), (10000, len(delta)), replace=True), axis=1)
            out.append({'Stage': stage, 'Max_Steepness_Per_Decade': cap, 'Stations': len(d),
                        'Median_Tanh_RMSE_Days': d.tanh_rmse.median(),
                        'Median_Linear_RMSE_Days': d.Linear_RMSE_Days.median(), 'Median_Difference': delta.median(),
                        'Bootstrap_Lower': np.quantile(boot, .025), 'Bootstrap_Upper': np.quantile(boot, .975),
                        'Wins': int((delta < 0).sum())})
    pd.DataFrame(out).to_csv('data/paper_nld_tanh_cap_sensitivity.csv', index=False, float_format='%.6f')
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == '__main__':
    phen, aud = load()
    main_fit(phen, aud)
    cap_sensitivity(phen, aud)
