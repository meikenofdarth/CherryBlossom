# Research roadmap: daily thermal response and bloom dynamics

## Direction

The next research phase will focus on the within-season temperature process. The annual series contain only one bloom event per year and station, which limits what they can reveal about nonlinear dynamics. Daily temperature is available for 20 JMA stations, so the main opportunity is to model how temperature accumulates into first and full bloom.

The primary avenue is a learned thermal-time model:

\[
\frac{dS}{dt}=R(T(t)), \qquad \text{bloom occurs at the first }t\text{ such that }S(t)\geq F^*.
\]

Learn the response law \(R(T)\) from observed bloom dates instead of fixing it to positive degree-days. Begin with a monotone spline; compare a small neural network only if the sample size and validation support it. Daylength, calculated from station latitude and date, is an optional second input. The main fitting criterion is that accumulated thermal time at each observed bloom date be as consistent as possible within the training data, while validation measures prediction of held-out bloom dates.

## Priorities

### 1. Extend and validate daily weather data

The official JMA daily layer has now been extended to November--May for all 20 stations. The combined extract contains 305,826 station-days over 1952-11-01--2024-12-31. Of 10,092 station-months represented, 9,923 are complete; retain the incomplete-month flags in any model eligibility rules. Reproducible assembly and coverage outputs are produced by `scripts/prepare_seasonal_weather.py`.

An older Open-Meteo monthly summary exists for February and March at 19 stations. Compared with JMA daily means aggregated by month, its 2,734 paired station-month-years have pooled bias **−0.99 °C**, MAE **1.12 °C**, RMSE **1.28 °C**, and correlation **0.988**. Median within-station/month correlation is about **0.95**.

**Daily source validation complete.** The November--May Open-Meteo extract contains 305,640 days for all 20 sites (1953--2024). It matches 305,338 JMA station-days; the remaining 488 JMA rows are November--December 1952 for eight sites, before the Open-Meteo request window. On matched daily values, pooled bias (Open-Meteo minus JMA) is **−0.85 °C**, MAE **1.24 °C**, RMSE **1.56 °C**, and correlation **0.984**. Median station-level values are bias **−0.94 °C**, MAE **1.25 °C**, RMSE **1.48 °C**, and correlation **0.982**. Bias varies by station and month, so do not treat reanalysis as interchangeable with JMA or apply it to wider spatial modeling without an explicit bias-correction/transfer evaluation. Same-day metrics are in `data/weather_source_daily_validation_summary.csv`.

**Deliverable:** a reproducible station-day table covering the chilling and forcing season, with a documented validation of gridded/reanalysis temperatures against JMA observations.

### 2. Fit and compare temperature-response laws

**Matched empirical baseline established.** `scripts/validate_daily_thermal_baseline.py` uses common JMA daily coverage of at least 95% over November 1--May 31 and fits the existing February--March linear temperature comparator within each fold. It covers 20 stations and first/full bloom separately. Median chronological RMSE is **3.41 days** (first bloom) and **3.82 days** (full bloom); zero-local-year LOSO with pooled temperature plus latitude is **4.46** and **4.90 days**, respectively. These are reference scores for the new thermal laws, not final response-model results. Exact predictions and fold-level scores are in `data/daily_thermal_baseline_predictions.csv` and `data/daily_thermal_baseline_scores.csv`.

**Initial daily response-law comparison complete (exploratory).** `scripts/fit_daily_thermal_response.py` fits first and full bloom separately, selects the accumulation start (Nov 1, Dec 1, Jan 1, or Feb 1) and response parameters inside each training fold, and estimates a station-specific threshold from training events for chronological prediction. Candidate laws are a calibrated degree-day ramp, Q10-style exponential, sigmoid, and smooth monotone spline. The fitted objective makes accumulated state at observed bloom consistent within station; held-out scores use first passage under the observed daily JMA temperatures.

No process law beat the matched linear comparator. Median chronological RMSE (first/full bloom) was 5.99/6.01 days for degree-days, 4.79/4.86 for Q10, 5.05/4.93 for sigmoid, and 5.23/5.18 for the learned spline; the station-specific linear comparator was 3.41/3.82. Zero-local-year LOSO RMSE was 16.33/16.89 for degree-days, 5.45/5.68 for Q10, 6.26/5.45 for sigmoid, and 5.80/5.86 for the spline, compared with 4.46/4.90 for pooled temperature plus latitude. Thus the current process formulation does not yet improve prediction. The spline curve is weakly saturating above about 10 °C, but response behavior at the warm edge has limited data support. The fold curves are in `plots/daily_thermal_response_curves.png` and `data/daily_thermal_response_curves.csv`.

**Station-threshold calibration check complete.** `scripts/thermal_station_calibration_curve.py` holds out the final years of each station after a fixed 20-year prefix, calibrates \(F^*\) on the first 0, 1, 2, 5, 10, or 20 local years, and compares with pooled temperature plus latitude on the same held-out years. With two local calibration years, median Q10 RMSE is 5.05/4.67 days (first/full bloom), versus 4.79/5.18 for the baseline. The paired station-bootstrap intervals for median RMSE differences include zero (first bloom \([-0.54,1.01]\), full bloom \([-1.34,0.60]\) days). Local calibration greatly reduces the degree-day model's zero-year transfer error, but no candidate shows a clear, stable improvement over the baseline. See `data/thermal_station_calibration_scores.csv` and `data/thermal_station_calibration_summary.csv`.

**Shared-law threshold learning curve complete.** `scripts/shared_threshold_calibration_curve.py` holds out each of the 20 stations, fits the Q10 response on the other stations through 2005, calibrates the held-out station's ordered stage thresholds with 0, 1, 2, 5, 10, or 20 earliest local years, and evaluates 2006--2024. With zero local years, median RMSE is 7.06/6.64 days for first/full bloom; with two local years it is 4.98/5.32; with five it is 5.05/5.17. The same-period pooled linear comparator is 6.12/6.68. Paired station-bootstrap intervals for the RMSE differences include zero for most sample sizes (full bloom at 20 years narrowly excludes zero), so calibration is promising but uncertain with only 20 stations. Scores and paired uncertainty are in `data/shared_threshold_calibration_curve.csv` and `data/shared_threshold_calibration_summary.csv`.

Fit models for first bloom and full bloom separately. Compare:

- the current matched linear temperature baseline;
- a calibrated degree-day model with fitted start date, base temperature, and forcing threshold \((t_0,T_b,F^*)\);
- parametric response laws, including sigmoid and Q10/Arrhenius-style forms where numerically appropriate;
- a learned monotone spline for \(R(T)\), with optional daylength input.

For each training fold, fit model parameters using training data only. For the smooth law, minimize the variation in accumulated \(S\) at observed bloom dates, with regularization that discourages implausible roughness. Convert the fitted accumulation rule to a predicted first-passage bloom date for held-out observations. Report the learned \(R(T)\) curve and uncertainty or fold-to-fold stability.

Evaluate with chronological rolling-origin validation and leave-one-station-out (LOSO) validation. Keep data splits, response targets, and station/year eligibility matched across models. Compare RMSE and mean error, and report station-level as well as pooled scores. The existing February--March layer and eight-station LOSO results are preliminary; they are not sufficient evidence of a universal response law.

**Deliverable:** an interpretable response curve and a matched validation table, including transfer performance and parameter stability.

### 3. Measure station calibration needs

Station offsets may reflect cultivar, observer, microclimate, or other local factors. Quantify the amount of local bloom history needed to calibrate a new station's threshold \(F^*\): hold out stations, expose the model to increasing numbers of their local years, estimate the local threshold from those years, and score subsequent years. Compare zero-year pooled transfer with calibrated transfer.

**Deliverable:** a learning curve for LOSO prediction error versus local calibration years, with uncertainty across held-out stations.

### 4. Explain the duration--latitude pattern with sensitivity kernels

**Seasonal-window rematch complete (exploratory).** `scripts/rematch_station_temperature_windows.py` compares the legacy February--March mean with station-specific windows whose bounds are fixed from 1954--1990 bloom-date climatology: November to median first bloom, the final 30 days before median first bloom, and median first-to-full-bloom interval. Temperature windows are therefore not selected using each test year's outcome. Outputs are `data/station_seasonal_window_panel.csv` and `data/station_seasonal_window_slopes.csv`. At Kyoto, the year-adjusted duration slope is +0.95 days/°C for February--March, +0.52 for November-to-first-bloom, approximately zero for the final 30 days before first bloom, and −0.32 for the climatological first-to-full interval. At Wakkanai, the legacy and November-to-first slopes are near zero while the first-to-full slope is −0.22. This confirms substantial window dependence; these are observational associations and the interval window is climatological, not a causal exposure assignment.

**Shared two-threshold model and kernels complete (initial evaluation).** `scripts/fit_shared_two_threshold_model.py` fits one common (R(T)) per candidate law to first- and full-bloom events, with station-by-stage thresholds. It enforces (F^*_{\mathrm{first}}<F^*_{\mathrm{full}}) for local chronological calibration and pooled zero-local-year LOSO transfer. All 60 chronological station-fold threshold pairs and all 20 pooled LOSO threshold pairs were ordered for each law; predicted full bloom was not earlier than first bloom in paired predictions. However, the process laws still trail the matched linear comparators: median chronological Q10 RMSE is 4.79/4.86 days (first/full), versus 3.41/3.83; LOSO Q10 is 5.45/5.68 versus 4.46/4.90. Results for all candidate laws are in `data/shared_two_threshold_scores.csv`; the plotted learned curves are in `plots/shared_two_threshold_response.png`.

The common Q10 law's finite-difference kernels, evaluated on 1991--2005 after training through 1990, are in `data/shared_two_threshold_sensitivity_kernels.csv` and are generated by `scripts/shared_two_threshold_sensitivity_kernels.py`. Mean absolute daily duration sensitivity is 0.0012 days/°C, indicating near-cancellation between first- and full-bloom responses in this model. This is a conditional model diagnostic, not evidence of causal insensitivity. The mechanistic duration explanation remains unresolved: the shared structure is coherent and ordered, but does not yet predict dates better than the baseline or show a substantial daily duration kernel.

**Robustness checks complete (first pass).** `scripts/robustness_seasonal_windows.py` repeats the observed duration-slope comparison for three training climatologies (1954--1980, 1954--1990, 1954--2000) and 90%, 95%, and 99% window coverage. The median year-adjusted station slope for the climatological first-to-full interval remains between **−0.23 and −0.24 days/°C**, with negative slopes at 19/20 stations in the two later climatology periods. The last-30-day window remains near zero (median between −0.046 and −0.003); coverage threshold had little effect because the available records mostly passed all three cutoffs. `data/station_seasonal_window_robustness.csv` and `_panel.csv` hold the results. This supports a real window-dependent association in this sample, though not causation.

`scripts/check_shared_duration_window_mechanism.py` pairs chronological shared-model predictions with the same temperature windows. For Q10, predicted duration recovers observed station slope signs at **17/19** sites for the climatological first-to-full window, versus **7/19** for legacy February--March. Yet its median predicted station slope is only −0.10 days/°C against an observed median of −0.19; station-slope Spearman correlation is −0.24. Prediction errors remain about 2.44 days pooled, so sign agreement alone is not strong mechanism validation. The spline and sigmoid are also included in `data/shared_duration_window_mechanism.csv`.

`scripts/shared_kernel_stability.py` refits the shared Q10 law at three chronological cutoffs and evaluates on the following periods. Mean station-level mean-absolute duration sensitivity stays near **0.0020 days/°C** (station-bootstrap 95% intervals roughly 0.0018--0.0022) across all folds; selected start remains Nov 1 and beta 0.025. The kernel estimate is stable under these splits, but the bootstrap resamples stations only and does not include year or parameter uncertainty. Fold summaries and daily curves are in `data/shared_kernel_stability.csv` and `data/shared_kernel_stability_daily.csv`.

**Calendar-year block uncertainty added.** `scripts/block_bootstrap_window_mechanism.py` resamples five-year calendar blocks jointly across stations (1,000 replicates), preserving common climate years. For the observed first-to-full window, the median year-adjusted station slope is about **−0.21 days/°C** with a 95% block interval **[−0.30, −0.09]**. The shared Q10 model's median predicted slope is **−0.10** [−0.13, −0.06]. Slope-sign agreement is 0.80 [0.56, 0.95], but station-slope rank correspondence remains weak (Spearman 0.01 [−0.40, 0.50]). For February--March, the observed median slope is positive (0.54 [0.25, 0.89]) while Q10's median is near zero (−0.04 [−0.10, 0.03]); the sign-agreement interval is broad. Thus the shared model partially reproduces the seasonal-window sign reversal, but it substantially attenuates the observed slopes and does not recover which stations have stronger effects. Intervals are conditional on fixed fitted predictions and window definitions; they do not include model refitting or climatological-boundary uncertainty. Full results are in `data/window_mechanism_block_bootstrap.csv`.

**Window-boundary and model-refit uncertainty complete (first pass).** `scripts/window_boundary_bootstrap.py` resamples 1954--1990 phenology years in five-year blocks (500 draws), recalculates station median bloom dates, and recomputes seasonal-window associations. The first-to-full median slope is **−0.226 days/°C** [−0.276, −0.200], the November-to-first slope is **+0.549** [0.539, 0.565], and last-30-day-before-first is **−0.029** [−0.066, −0.009]. These intervals propagate boundary uncertainty and shared-year resampling for the observed association. Separately, `scripts/shared_q10_refit_bootstrap.py` refits the shared Q10 start and rate parameter under 200 five-year block resamples of training years; Nov 1 and beta 0.025 are selected in every draw. On 1991--2005 test data, median first/full RMSE is 4.85/4.96 days, with bootstrap 95% ranges 4.67--5.01 / 4.75--5.14. This narrow fit stability reflects the coarse candidate grid and must not be read as full model uncertainty.

**Earlier out-of-fold mechanism check:** using the legacy February--March summary for comparability, subtracting separate Q10 first- and full-bloom predictions from the non-overlapping 1991--2024 chronological test periods reproduces the observed duration--temperature slope sign at **6 of 20** stations; Spearman correlation of observed and predicted station slopes is **0.087** and median duration RMSE is **2.23 days**. No predicted station-year has full bloom before first bloom. This weak, season-window-sensitive diagnostic predates the shared-law fit. Details are in `data/oof_duration_response_check.csv`.

The first calendar-day sensitivity pass uses the through-1990 Q10 fits and local thresholds to calculate finite-difference \(\partial D/\partial T(d)\) over 1991--2005. Its station/day summaries are in `data/thermal_sensitivity_kernels.csv`. Treat these as conditional model sensitivities: the date model itself has not beaten the linear baseline, and the duration result shows that its current structure does not reproduce the regional slope pattern.

The first window robustness pass is complete. Before strong interpretation, uncertainty should be assessed with calendar-year block resampling and the window bounds themselves should be varied continuously or by biologically motivated chilling/forcing periods. The legacy February--March comparison is poorly aligned for northern stations such as Wakkanai, which blooms in May.

The core shared-law, window, threshold-calibration, kernel-stability, and block-uncertainty analyses are now complete for the available data. The current results do not clearly explain the historical opposite Kyoto/Wakkanai slopes: predicted slope magnitudes are attenuated and station-slope rank correspondence is weak. Keep the mechanism claim tentative. Further refinements would require a wider response model or additional covariates and belong with the expanded suggestions rather than blocking the next research direction.

**Deliverable:** station-specific day-of-season sensitivity kernels and a two-threshold mechanism check. A successful match supports a mechanism; a failure directs attention to observation practice, station metadata, and model omissions.

### 5. Professor's tipping-point paper: current status and next test

**Completed descriptive analogue:** `scripts/kyoto_transition_models.py` already compares linear, segmented, and smooth logistic-transition trends for Kyoto bloom DOY and temperature series. The smooth link is mathematically equivalent to a tanh ramp. The fitted bloom transition is extremely broad (about 137 years from 10% to 90%), and the segmented fit chooses the earliest allowed break. These full-record fits are descriptive and do not establish a biological regime shift. The long reconstructed temperature series is not independent of bloom observations.

The supplied paper, *Predicting climatic tipping points* (`jb_etal_chaos_tippingpts.pdf`), goes beyond fitting a few time segments. It smooths CO2 data, estimates derivatives, partitions derivative-versus-state curves into phases, fits a generalized logistic ODE in each phase, joins the phase-specific parameters with a shared logistic/tanh transition, and studies equilibria and saddle-manifold geometry to define rate-induced tipping. The bloom records do not presently provide a comparable continuously observed state trajectory or evidence for those equilibria and basin boundaries, so the paper's ODE and tipping claim should not be transplanted directly.

**Paper-inspired Kyoto pilot complete (H43).** The existing transition script now pairs Kyoto full-bloom dates with observed March temperature over 118 years and evaluates four expanding chronological cutoffs (1960, 1970, 1980, 1990). The constant-slope model beats a trend-only reference at every cutoff. A time-varying slope adds no stable gain in the first three folds and performs worse in the latest, shortest test fold (15 years). Its fitted transition moves to parameter bounds across cutoffs, so it is weakly identified and not evidence of tipping. See H43 and `data/kyoto_temperature_slope_transition.csv` plus held-out predictions.

This is a single-station pilot. If it is included in the eventual report, label it exploratory and predictive. The cutoffs are overlapping stability checks. Further work would need temperature-window sensitivity and uncertainty that refits the model; do not claim a regime shift from this result.

**Gemini-plan hourly feasibility check (H44; bounded pilot complete):** A retained one-off analysis script compares the two daily-extrema reconstructions against observed JMA hours at Kyoto in 2021--22 and 2022--23 and Kagoshima in 2022--23. All three exports have 5,088 consecutive complete records with quality/homogeneity 8/1, and each has 5,040 matched interior hours. Correct observed 0--7.2 °C chill-hour totals are 1,790 (Kyoto 2021--22), 1,465 (Kyoto 2022--23), and 606 (Kagoshima). Piecewise-linear hourly RMSEs are 1.453, 1.573, and 1.496 °C; Linvill RMSEs are 1.538, 1.686, and 1.630 °C, respectively. The reconstructed chill-hour totals are Kyoto 1,649/1,359 and Kagoshima 546 for the linear method, versus 1,699/1,421 and 652 for Linvill. Error direction varies at Kagoshima, so neither curve is a validated substitute for observed hourly data or cultivar-specific chill portions. See H44 and `scripts/h44_hourly_reconstruction_check.py` for equations, timing conventions, and full scores. The relevant Linvill source is the 1990 HortScience paper linked in H44.

**Next step:** The bounded cross-station feasibility check is complete. Any chill-portion calculation should use the observed hourly series as a diagnostic and keep cultivar thresholds unresolved. Do not scale synthetic hourly estimates into a historical Dynamic Model without a separate validation design. Report writing remains deferred.

### 6. Optional extensions after the core model

Choose extensions according to the desired emphasis and available time:

- **Bloom-front speed (low effort):** estimate bloom-date gradients over latitude within sliding decades, convert to front speed, and test change over time.
- **Climate network (medium effort):** correlate detrended anomalies across the 102 stations, identify communities, compare with geography and the 20-station temperature network, and assess synchronization of extreme early years such as 2002, 2020, and 2021.
- **Gaussian-process field (medium effort):** model bloom date over latitude, longitude, and year with Matérn kernels; report spatial and temporal length scales and interpolation uncertainty.
- **Nonlinear response and extremes (low effort):** fit a monotone GAM of bloom date against temperature to check curvature/saturation; fit a time-varying-location GEV for early extremes and estimate return periods, including the extremeness of 2021 against a pre-1950 Kyoto reference where data support it.

## Recommended sequence

1. Extend the daily temperature table to November--May and validate non-JMA weather against the 20 official JMA stations.
2. Build matched chronological and LOSO splits and establish a common linear baseline.
3. Fit calibrated degree-day and parametric thermal laws, then the monotone learned response law.
4. Compare predictive performance, inspect the learned \(R(T)\) curve, and quantify fold-to-fold stability.
5. Run the local-threshold calibration learning curve for new stations.
6. Complete for the current JMA data: rematch seasonal windows; fit shared response laws with ordered thresholds; evaluate seasonal duration slopes and sensitivity kernels; and assess station calibration, fold, boundary, model-refit, and calendar-block uncertainty.
7. **JMA max/min source validation and nested feature follow-up complete.** The 20-station JMA extrema fetch succeeded for 10,078/10,080 station-months; the two remaining failed months do not overlap the modeled pre-bloom windows. Open-Meteo pre-bloom Tmax/Tmin show sizeable, station-varying biases against JMA. In a nested three-period comparison on the common 18-station panel, JMA Tmax was selected in all four later-period first/full-bloom folds and improved held-out RMSE there; early 1981--1990 folds selected Open-Meteo features and did not show clear gains. See `jma_extremes_validation_summary.csv`, `jma_extremes_nested_scores.csv`, and H41 in the research log. This closes the current max/min validation phase. Do not fetch more max/min data for this question. The result is predictive, not causal, and the feature panel and station count remain modest. Coast distance remains unvalidated and Kuroshio/SST data are absent. The broad chill/forcing grid is exploratory; retain the earlier leakage-controlled conclusion that chilling has no demonstrated transfer benefit.
8. The tipping-paper comparison remains a concise optional bridge if it supports the report narrative.

## Guardrails and deprioritized methods

- Do not treat a good fit at observed bloom dates as sufficient: require held-out date prediction.
- Keep weather-source validation, chronological validation, and spatial transfer results visible and separate.
- Distinguish physical response parameters from station-specific calibration offsets.
- Preserve actual year gaps and keep first bloom, full bloom, and duration as separate outcomes.
- Report assumptions about species labels, observation practices, and temperature proxies.
- Defer additional phase-plane or recurrence work, SINDy-style equation discovery, convergent cross mapping, and deep architectures without new covariates. Annual derivatives are noisy, and these approaches do not address the principal data opportunity.

## How this relates to the completed work

The earlier annual-series dynamics, surrogate, power, duration, network, Kyoto-transition, and initial thermal-model analyses remain documented in [research_log.md](research_log.md), [data_inventory.md](data_inventory.md), and the report. They motivate this pivot but are not the next work plan. In particular, the prior 400-degree-day rule was not calibrated, and the eight-station February--March LOSO errors show why broader seasonal weather coverage and station calibration should be tested.
