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

(none yet)
