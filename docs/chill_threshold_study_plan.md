# Chill-threshold study: pre-specified plan

**Written:** 2026-12-03, before any model in this study was fitted. Changes after results are seen must be logged below under "Deviations".

## Question

Where does winter warming stop advancing Somei-yoshino bloom and start delaying it, and do models trained on ordinary winters predict bloom after the warmest winters?

1. Is the effect of winter temperature on bloom date positive (delay) at warm-winter stations and near zero or negative at cold-winter stations?
2. At what winter temperature does the sign switch, with what uncertainty?
3. On each station's warmest winters, held out, does adding winter temperature or a chill–forcing mechanism beat a forcing-only linear model?

## Literature position (gap check)

- Hsu, Yun & Kim (2023, *Agric. For. Meteorol.* 339:109571; abstract only read) report that reduced chilling delays Yoshino bloom at low latitudes in Japan, more in recent years, using a chilling–forcing approach. The 2020 poster by the same group (13 Japanese sites, cold/warm winter–spring year classes, ANOVA) shows the same pattern. Neither, as far as read, controls the annual observed taxon, estimates a switch temperature, or tests prediction on held-out warm winters. **Full text of the 2023 paper must be checked before any write-up.**
- Shin et al. (2025, *Int. J. Biometeorol.* 69:275) model the chill–heat trade-off at Hachijojima (one site) with linear/log-linear requirement functions.
- Maruoka & Itoh (2009) projected bloom failure in southern Kyushu.

Our possible contributions: annual target-taxon control; a switch-point estimate with uncertainty from both space and time; warm-winter out-of-sample tests; a check that the result is not an artefact of calendar-window linear models.

## Data and cohort

- Bloom: `data/station_year_phenology.csv`, first bloom (primary) and full bloom (secondary).
- Taxon: `data/station_year_species_audit.csv`; keep station-years whose assigned target taxon for that stage is Somei-yoshino. Ezo-yamazakura stations are excluded from the primary analysis.
- Weather: `data/jma_daily_nov_may_available.csv` (JMA daily mean, Nov–May, 20 stations, seasons 1953–2024). A season s runs from 1 Nov of year s−1 to 31 May of year s.
- A station-season is used only if each window below has ≥ 90% of its days.
- Stations need ≥ 20 eligible seasons.

## Variables (fixed in advance; no tuning)

- **Tw**, winter temperature: mean daily temperature, 1 Dec – 31 Jan.
- **CD**, chill days: number of days, 1 Nov – 28 Feb, with daily mean between 0 and 7.2 °C.
- **F**, forcing temperature: mean daily temperature over the 30 days ending on the station's mean bloom DOY, with the mean taken over training seasons only.
- **GDD(t)**: sum of max(0, T − 5 °C) from 1 Feb to day t.

## Models

All have station-specific intercepts or requirements.

- **M0, forcing only:** D = a_s + β_F·F.
- **M1, + winter temperature:** D = a_s + β_F·F + β_W·Tw.
- **M2, hinge in winter temperature:** D = a_s + β_F·F + β_1·Tw + β_2·max(0, Tw − θ). θ is chosen from a 4.0–10.0 °C grid (0.25 °C steps) by training SSE.
- **M3, chill–forcing trade-off (log-linear requirement):** bloom is the first day t ≥ 1 Feb with GDD(t) ≥ R, where log R = log k_s − c·CD. Estimate c and k_s by regressing log(GDD at observed bloom) on CD with station intercepts, then predict by first passage.

## Switch-point estimates

- **S1, spatial:** fit M1 separately per station on all seasons and regress the station β_W on station mean Tw (weights 1/SE²). The switch is the Tw where the fitted line crosses zero. 95% interval from 2,000 bootstrap resamples of stations.
- **S2, pooled hinge:** fit M2 on all seasons. The switch is θ if β_1 ≤ 0 < β_1 + β_2. 95% interval from 2,000 bootstrap resamples of stations.

## Validation

- **V1, primary, warm-winter holdout:** within each station, test = the warmest 20% of seasons by Tw; train = the rest. Contrast: the coldest 20% held out the same way.
- **V2, chronological:** train seasons ≤ 1995, test 1996–2024.
- Metrics: RMSE, bias and predictive R² within station. Report paired model-minus-M0 RMSE per station, the median, and a 95% interval from 2,000 bootstrap resamples of stations. Warm-station subgroup: mean Tw ≥ 7 °C.

## Directional hypotheses and decision rule

- **H1:** β_W > 0 at stations with mean Tw ≥ 7 °C; β_W ≤ 0 or ≈ 0 at stations with mean Tw < 3 °C.
- **H2:** the S1 and S2 switch points lie between 4 and 10 °C, and their intervals do not span the whole range.
- **H3:** in V1, M1, M2 or M3 beats M0 by at least 0.3 days in median paired RMSE at warm stations, without losing more than 0.3 days at cold stations.

**Proceed** to the full-network data request only if H1 holds at most warm stations and H3 holds for at least one model. If the pilot is null but the warm-station sample is clearly too small (< 4 stations), say so and treat the full network as a power question, not a confirmation.

## Sensitivity checks (reported, not used for decisions)

Full bloom; a linear year term in M0–M2; Tw as 1 Nov – 31 Jan mean; Ezo-yamazakura stations analysed separately.

## Deviations

1. **Cohort.** 16 stations are Somei-yoshino throughout. Iwamizawa is included only for seasons up to 1980, when its assigned taxon was Somei-yoshino. Total: 17 stations, 1,149 first-bloom seasons. This follows the taxon rule as written; noted because the station count differs from the 20 weather stations.
2. **Warm/cold groups.** Groups use station mean Tw over the eligible seasons: warm ≥ 7 °C (6 stations), cold < 3 °C (5 stations). The cold threshold of 3 °C is taken from H1; the plan did not say whether the < 3 °C group should also be used for the cold-station side of H3. It is used for both.
3. **No other changes.** Variables, grids, models, splits, seeds and bootstrap counts are as written. S1 fell outside the pre-specified range; it is reported as is, with no change to the method.

## Results (2026-12-03, `scripts/chill_threshold_pilot.py`)

Figure: `plots/chill_pilot/chill_threshold_pilot.png`. Data: `data/chill_pilot_*.csv`.

**H1 (sign of the winter effect): holds.** First-bloom β_W (days per °C of Dec–Jan mean, M1 per station) is positive at all 6 warm stations: Fukuoka 0.14, Kochi 0.88, Oita 1.05, Shizuoka 1.63, Kagoshima 1.63, Miyazaki 2.24. It is negative at all 5 cold stations: Iwamizawa −0.14, Aomori −0.38, Yamagata −0.56, Akita −0.58, Nagano −1.13. Mid-range stations are near zero, apart from Kobe (0.67) and Osaka (0.56).

**H2 (switch between 4 and 10 °C): partly holds.**

| Estimate | First bloom | Full bloom | + year term | Tw = Nov–Jan |
|---|---|---|---|---|
| S1 spatial zero crossing | 2.97 °C (0.87–4.68) | 2.43 (0.61–3.93) | 2.45 (0.31–4.30) | 4.04 (1.49–5.78) |
| S2 pooled hinge θ | 7.50 °C (5.25–8.00) | 7.00 (4.75–7.75) | 7.50 (5.50–8.00) | 9.25 (7.00–9.75) |

For first bloom, the S2 slope is −0.36 d/°C below θ and +2.62 above it. S2 is inside the range, and its interval is narrow. S1 is below the range. The two estimates answer different questions:

- S1 fits a straight line through station slopes that are flat between about 4 and 6 °C, so it marks where the station average turns positive.
- S2 marks where the within-station response steepens.

Both are reported. Neither is chosen after seeing the results.

**H3 (warm-winter prediction): holds for M2.** Each cell is the median paired RMSE difference versus M0, with the 95% station-bootstrap interval in brackets and the number of stations improved. V1 holds out the warmest 20% of winters.

| Stage | Model | Warm stations (n = 6), M0 RMSE | Warm stations: Δ | Cold stations (n = 5), M0 RMSE | Cold stations: Δ |
|---|---|---|---|---|---|
| First | M1 | 4.77 | −0.14 [−0.18, −0.07], 6/6 | 3.38 | +0.07, 1/5 |
| First | M2 | 4.77 | −1.42 [−2.64, −0.30], 5/6 | 3.38 | −0.15, 4/5 |
| First | M3 | 4.77 | −0.72 [−1.80, +0.80], 4/6 | 3.38 | +0.04, 2/5 |
| Full | M2 | 5.80 | −1.92 [−2.39, −1.14], 6/6 | 3.38 | −0.02, 3/5 |
| Full | M3 | 5.80 | −1.67 [−2.14, −0.59], 6/6 | 3.38 | +0.48, 2/5 |

Contrasts:

- **Coldest 20% held out.** M1 hurts cold stations (+1.22 d first bloom, +2.08 full bloom), because a single linear winter term transfers badly across the switch. M2 does not (−0.09 first, +0.19 full).
- **Chronological (train ≤ 1995).** M2 helps both groups modestly: warm −0.38, cold −0.19 (first bloom). M3 helps cold stations most (−0.85 first, −1.88 full).

**Decision.** H1 holds at every warm station, and H3 holds for M2 on both stages. The pre-specified rule therefore says: proceed to the full Somei-yoshino network. There are 81 stations with ≥ 20 Somei-yoshino seasons in the audit; the pilot used 16 of them with daily weather.

**Caveats for the full study**

- Only 6 warm stations.
- Tw and F are correlated (warm winters tend to precede warm springs), so β_W is a partial effect.
- The hinge may partly absorb nonlinearity in the forcing response. The full study should add a spline in F as a check.
- The CD proxy uses daily means, not hourly chill.
- Hsu, Yun & Kim (2023) must be read in full before any novelty claim.

## Full-network run: additions fixed before fitting (2026-12-03)

The pilot met the decision rule, so the same analysis is run on all Somei-yoshino stations. The script functions, variables, grids, splits, seeds and bootstrap counts are unchanged. The cohort and warm/cold groups follow the rules above, and H1–H3 are evaluated again on the larger set.

- **Weather.** The 20 pilot stations use `jma_daily_nov_may_available.csv`, as before. The 64 new stations use `jma_daily_full_network_obsdl.csv`, keeping only JMA quality code 8 (normal), which matches the pilot pages.
- **Sensitivity: homogeneity breaks** (chosen by the user before fitting; reported, not used for decisions). Each station is split into segments between breaks, and each segment is treated as its own unit: own intercept, own slope, own warm/cold holdout. Rules:
  - **Breaks at the 64 new stations:** a change in JMA's homogeneity number in the bulk download.
  - **Breaks at the pilot stations:** JMA relocation events whose mean-temperature status is 3 ("relocation correction"), from `jma_weather_station_move_events.csv`. Events with status 2 ("series connection") count as no break. This is an assumption: the bulk download's homogeneity numbers are not available for these stations.
  - **Seasons crossing a break:** a season whose 1 Nov – 31 May window contains a break is dropped.
  - **Short segments:** segments with fewer than 20 seasons are dropped.

## Full-network results (2026-12-03, `scripts/chill_threshold_full.py`)

Figure: `plots/chill_full/chill_threshold_full.png`. Data: `data/chill_full_*.csv`.

The cohort is 81 stations and 5,097 first-bloom seasons (5,066 full bloom): 22 warm stations (mean Tw ≥ 7 °C) and 20 cold (< 3 °C). The pooled-hinge bootstrap uses within-station demeaning instead of station dummies. This gives the same least-squares fit, and `--check-pilot` reproduces every pilot switch-point value and interval.

**H1 (sign of the winter effect): holds at every station.** β_W > 0 at all 22 warm stations, from Fukuoka 0.14 to Hachijojima 5.05 d/°C. β_W < 0 at all 20 cold stations, from −0.14 to −1.24.

**H2 (switch between 4 and 10 °C): S2 holds; S1 again falls just below 4 °C.**

| Variant | S1 spatial crossing | S2 pooled hinge θ | Hinge slopes (below / above, d/°C) |
|---|---|---|---|
| First bloom | 3.78 (3.12–4.36) | 7.50 (5.50–8.00) | −0.26 / +2.83 |
| Full bloom | 3.10 (2.44–3.70) | 7.00 (5.25–7.75) | −0.22 / +2.79 |
| First, + year term | 3.57 (2.83–4.22) | 7.00 (5.50–7.75) | −0.31 / +2.35 |
| First, Tw = Nov–Jan | 4.73 (4.04–5.40) | 8.75 (7.25–9.25) | −0.17 / +2.86 |
| First, split at homogeneity breaks (90 units) | 3.80 (3.15–4.36) | 7.00 (5.50–7.75) | −0.39 / +2.19 |
| Full, split at homogeneity breaks | 3.16 (2.54–3.82) | 7.00 (5.50–7.50) | −0.26 / +2.68 |

The intervals are about half as wide as in the pilot. Station slopes are flat below about 4 °C and rise steeply above about 6–7 °C (panel a), so a straight line crosses zero below the point where the response bends. The hinge is the better description of the bend.

**H3 (warm-winter prediction): holds for M2, and for M3 on full bloom.** The table gives the change in median RMSE versus M0 when the warmest 20% of winters are held out, with the 95% interval in brackets and the number of stations improved.

| Stage / variant | Model | Warm stations | Cold stations |
|---|---|---|---|
| First / primary | M1 | −0.11 [−0.13, −0.08], 22/22 | +0.05 |
| First / primary | M2 | −1.05 [−1.26, −0.55], 19/22 | −0.14 |
| First / primary | M3 | −0.27 [−0.80, +0.32], 14/22 | −0.14 |
| Full / primary | M2 | −1.40 [−1.99, −1.26], 22/23 | −0.09 |
| Full / primary | M3 | −0.83 [−1.28, −0.19], 19/23 | −0.07 |
| First / homog | M2 | −1.00 [−1.23, −0.67], 23/26 | −0.15 |
| Full / homog | M2 | −1.45 [−2.02, −1.20], 25/26 | −0.09 |

Baseline RMSE (M0) at warm stations is 4.33 days for first bloom and 4.44 days for full bloom.

**Contrasts:**

- **Coldest winters held out.** M1 hurts cold stations (+0.83 first, +1.47 full), as in the pilot. M2 costs cold stations +0.06 (first) and +0.40 (full). The full-bloom figure exceeds 0.3 days, but this split is not part of the H3 rule.
- **Chronological (train ≤ 1995).** M2 helps both groups (warm −0.65, cold −0.08, first bloom). M3 helps cold stations (−0.45 first, −1.60 full) and hurts warm stations at full bloom (+0.67).

**Verdict.** H1 and H3 are confirmed on the full network. H2 is confirmed for the pooled hinge, but not for the straight-line spatial crossing, which sits at 3.1–3.8 °C (4.7 °C with the Nov–Jan window). Splitting stations at homogeneity breaks changes no conclusion.

**Caveats:**

- Three subtropical island stations (Hachijojima, Miyakejima, Tanegashima; mean Tw 10.9–12.7 °C) carry the largest slopes and residuals, and their M0 holdout errors are 5.8–10.9 days. A check without them has not been run, because it was not pre-specified. It should be added as a declared exploratory analysis.
- Tw–F correlation, forcing nonlinearity and the daily-mean chill proxy remain as listed for the pilot.
- Hsu, Yun & Kim (2023) must still be read in full before any claim that the result is new.

## Exploratory checks after the full-network results (declared before running, 2026-12-03)

These checks were not in the original plan. They are added because they test the two most obvious alternative explanations of the results above. They are labelled exploratory and do not change the verdict.

- **E1, without the subtropical islands.** Drop Hachijojima, Miyakejima and Tanegashima, and rerun first/primary and full/primary unchanged. The result counts as supported if S2 stays within 6.5–8.5 °C and the warm-station M2 gain in V1 is still ≥ 0.3 days, with its interval excluding 0.
- **E2, curved forcing.** Replace β_F·F with a cubic in F, using Fc = F − 10 °C: β_F1·Fc + β_F2·Fc² + β_F3·Fc³. Apply this in M0, M1 and M2 and in the per-station slopes, then rerun first/primary and full/primary. Same criteria as E1. If the winter bend were only absorbing curvature in the spring response, S2 should move or vanish and the M2 gain should shrink below 0.3 days.

### Exploratory check results (2026-12-03, `scripts/chill_threshold_checks.py`)

The script was self-tested first: with no extra forcing terms it reproduces `chill_full_switch.csv` to rounding.

| Check | Stage | S2 θ (95%) | Slopes below / above | Warm-station M2 change in V1 | Cold-station change | Sign pattern |
|---|---|---|---|---|---|---|
| E1, no islands (78 stations) | First | **5.75 (5.25–7.0)** | −0.58 / +1.25 | −0.76 [−0.98, −0.49], 18/19 | −0.13 | 19/19 warm positive, 20/20 cold negative |
| E1, no islands | Full | **6.0 (4.98–7.0)** | −0.42 / +1.78 | −1.20 [−1.52, −0.91], 19/20 | −0.07 | — |
| E2, cubic forcing | First | 7.5 (5.25–7.75) | −0.19 / +2.68 | −0.93 [−1.09, −0.55], 21/22 | −0.11 | 22/22, 20/20 |
| E2, cubic forcing | Full | 7.0 (5.0–7.5) | −0.12 / +2.65 | −1.42 [−1.89, −1.30], 22/23 | −0.09 | — |

**E2 passes.** Curvature in the spring-forcing response does not explain the winter bend.

**E1 passes on prediction but fails the declared location criterion** (S2 within 6.5–8.5 °C). Without the three islands, the bend sits at 5.75–6.0 °C, with a gentler slope above it. The 7.5 °C estimate is pulled up by the islands' very warm winters and steep delays. The winter effect is real and improves prediction on the mainland, but its switch point is known only to within about 6–7.5 °C.

`report.tex` §9, the abstract and the summary were corrected to "about 6–7.5 °C" and "0.8–1.4 days", and Table 6 gained two rows.
