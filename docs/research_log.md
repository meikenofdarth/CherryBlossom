# Cherry Blossom Bloom Dynamics: Research Log

This document records the project's workflow, hypotheses, tests, results and decisions. Add a dated entry when a substantial analysis changes what we believe about the data or the research question. Keep exploratory results and rejected hypotheses here rather than deleting them.

## How To Use This Log

For each major analysis, record:

- **Question or hypothesis:** what we expected to find.
- **Test:** data, model and time window used.
- **Result:** the numerical or visual outcome.
- **Decision:** how the result affects the project.
- **Files:** scripts, data and plots used.

The project summary in [project_summary.md](project_summary.md) is the current presentation and report overview. This log is the more detailed history behind it.

The forward-looking modelling architecture is in [research_architecture_plan.md](research_architecture_plan.md). Use it to choose the next experiment, then record the result here.

## Current Workflow

1. **Understand the assignment and sources.** The original goal is to study first bloom, full bloom and their rates of change across time and stations, then propose a temperature-based dynamical equation.
2. **Prepare Kyoto data.** Clean the Aono bloom and temperature records, distinguish observed from reconstructed temperatures, and analyse Kyoto's long historical record.
3. **Prepare JMA station data.** Reshape first-bloom and full-bloom tables from wide to long format, parse dates, normalize DOY, calculate actual durations and identify species groups.
4. **Run station trends.** Estimate first-bloom, full-bloom and duration trends with confidence intervals.
5. **Control comparability.** Use a common time window and minimum valid-year requirement to reduce station-window bias.
6. **Verify geography.** Replace approximate geocoded coordinates with official JMA station-master coordinates.
7. **Test regional structure.** Regress station averages and trends against latitude and inspect duration groups.
8. **Add temperature data.** Download February and March temperature summaries for selected stations and compare bloom timing and duration with temperature.
9. **Test a physical model.** Compare a thermal-sum rule with a simple statistical temperature model.
10. **Report cautiously.** Separate observed evidence from reconstructed data, exploratory analyses, unsupported causal claims and legacy outputs.

## Hypothesis Register

### H1: Kyoto bloom dates have changed over the long historical record

**Test:** Regress Aono Kyoto full-bloom DOY against year, with separate pre-1850, post-1850 and post-1950 periods.

**Result:** The pre-1850 trend is small at **+0.31 days/century**. The post-1850 trend is strongly earlier at **−7.53 days/century**. The post-1950 estimate is **−7.93 days/century**, with overlapping uncertainty relative to the post-1850 estimate.

**Decision:** **Supported for the modern period.** The data do not show a strong uniform trend throughout the entire 1200-year record, but they do show a clear modern advance, especially after approximately 1850.

**Files:** [kyoto_master_analysis.py](../scripts/kyoto_master_analysis.py), [kyoto_results.txt](../data/kyoto_results.txt), [step1_doy_vs_year.png](../plots/step1_doy_vs_year.png), [doy_trends_split.png](../plots/doy_trends_split.png).

### H2: Warmer March temperatures are associated with earlier Kyoto bloom

**Test:** Regress Kyoto bloom DOY against March temperature using only the 118 years with observed temperatures.

**Result:** Temperature sensitivity is **−2.99 days per degree Celsius**, 95% CI **[−3.39, −2.60]**, with $R^2 = 0.6623$.

**Decision:** **Strongly supported as an observational association.** It is not a claim that temperature is the only cause.

**Files:** [kyoto_master_analysis.py](../scripts/kyoto_master_analysis.py), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py), [kyoto_results.txt](../data/kyoto_results.txt), [kyoto_observed_doy_vs_temperature.png](../plots/kyoto_observed_doy_vs_temperature.png).

### H3: The original very high Kyoto temperature fit was valid

**Test:** Review the first analysis, which mixed observed temperatures with pre-instrumental temperatures reconstructed partly from bloom dates.

**Result:** The apparently very high fit was circular because bloom dates contributed to the reconstructed temperature predictor.

**Decision:** **Rejected.** Temperature claims use observed-temperature years only. The old mixed-temperature figures are retained as exploratory history but excluded from final evidence.

**Files:** [step2_doy_vs_temp.png](../plots/step2_doy_vs_temp.png), [step2_temp_residuals.png](../plots/step2_temp_residuals.png), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py).

### H4: The observed Kyoto temperature model has major residual dependence or an unexplained recent shift

**Test:** Inspect residuals versus year, calculate Durbin-Watson, and test post-1990 residuals.

**Result:** Durbin-Watson is **2.03**. Post-1990 residual mean is **−0.28 days**, with $p = 0.63$.

**Decision:** **No strong evidence found.** The model is not perfect, but these checks do not show strong autocorrelation or a statistically clear recent residual shift.

**Files:** [kyoto_master_analysis.py](../scripts/kyoto_master_analysis.py), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py), [residuals_vs_year_observed.png](../plots/residuals_vs_year_observed.png).

### H5: The temperature sensitivity changed after 1950

**Test:** Add a temperature-by-post-1950 interaction to the observed Kyoto regression.

**Result:** Interaction p-value is **0.22**.

**Decision:** **Not supported by this test.** There is no strong evidence that the March-temperature slope changed after 1950.

**Files:** [kyoto_master_analysis.py](../scripts/kyoto_master_analysis.py), [kyoto_results.txt](../data/kyoto_results.txt).

### H6: Most Japanese stations show earlier full bloom

**Test:** Calculate full-bloom trends for JMA stations and repeat them in common windows with at least 40 valid years.

**Result:** In 1961-2010, **98.6%** of Not stated stations and **87.5%** of Sargent stations have negative full-bloom trends. The Not stated median is **−1.27 days/decade** and the Sargent median is **−1.09 days/decade**.

The result is stable across additional windows. For Not stated stations, the negative-trend shares are **98.6%** in 1961-2010, **98.0%** in 1971-2020 and **97.9%** in 1976-2025. The median trends are **−1.27, −1.36 and −1.62 days/decade**.

**Decision:** **Strongly supported as a consistent station-network pattern.** This is reported using station shares and medians, not as 90 independent tests.

**Files:** [jma_deep_checks.py](../scripts/jma_deep_checks.py), [jma_window_robustness.py](../scripts/jma_window_robustness.py), [jma_trend_histogram.py](../scripts/jma_trend_histogram.py), [histogram_full_trends.png](../plots/histogram_full_trends.png).

### H7: Bloom duration has no meaningful geographic structure

**Test:** Compare duration trends across stations, then regress mean bloom date, full-bloom trend and duration trend against latitude for 73 Yoshino-group stations.

**Result:** Duration trends are more negative at higher latitudes. The latitude slope is **−0.104 days/decade per degree**, 95% CI **[−0.134, −0.073]**, with $R^2 = 0.395$. Southern and central stations more often lengthen, while northern stations more often shorten or remain flat.

The national duration median is window-sensitive: Not stated values are **+0.30, +0.24 and +0.10 days/decade** in the three windows above.

**Decision:** **Rejected in its simple national form.** A near-zero national median does not mean duration is spatially uniform. The regional pattern is promising but needs a model that accounts for temperature, latitude, station history and shared weather.

**Files:** [jma_latitude_analysis.py](../scripts/jma_latitude_analysis.py), [jma_window_robustness.py](../scripts/jma_window_robustness.py), [latitude_regressions.png](../plots/latitude_regressions.png), [aikawa_trend.png](../plots/aikawa_trend.png), [sparse_trend.png](../plots/sparse_trend.png).

### H8: The station coordinates are accurate enough for geographic analysis

**Test:** Compare the existing table with the official JMA AMeDAS station master.

**Result:** Several approximate coordinates were materially wrong, including Aikawa, Fukue, Kyoto, Nagano and the Osaka/Okayama pair. The table was replaced with official JMA coordinates. It now contains 91 rows, no missing coordinates and no duplicate coordinate pairs.

**Decision:** **Original hypothesis rejected; corrected table adopted.** All latitude results after this correction use the official station master.

**Files:** [update_jma_coordinates.py](../scripts/update_jma_coordinates.py), [station_coords_template.csv](../data/JMA-kaggle_dataest/station_coords_template.csv).

### H9: Warmer February-March conditions lengthen bloom duration everywhere

**Test:** Regress duration against mean February-March temperature for eight stations.

**Result:** The response differs by region. Kyoto is **+1.41 days per degree Celsius**, Fukuoka **+1.55**, Kagoshima **+1.06** and Osaka **+1.20**. Aomori is **−0.14**, Asahikawa **−0.14** and Yamagata **−0.07** days per degree Celsius.

**Decision:** **Rejected as a universal hypothesis.** The results are consistent with a regional response, but this remains preliminary because only eight stations have temperature data and the temperatures come from Open-Meteo rather than JMA monthly observations.

**Files:** [fetch_temperatures.py](../scripts/fetch_temperatures.py), [jma_temperature_sensitivity.py](../scripts/jma_temperature_sensitivity.py), [jma_temperatures.csv](../data/jma_temperatures.csv), [temperature_sensitivity.png](../plots/temperature_sensitivity.png).

### H10: A simple 400-degree thermal-sum rule predicts Kyoto bloom better than a statistical temperature model

**Test:** Accumulate positive daily temperatures from February 1 until 400 degree-days are reached. Compare the predicted bloom date with a linear model using mean February-March temperature.

**Result:** The 400-degree rule RMSE is **4.84 days**. The linear comparison model RMSE is **3.24 days** on the fitted comparison data.

**Decision:** **Not supported in the current implementation.** The thermal-sum idea remains biologically meaningful, but the threshold, base temperature, starting date and chilling treatment need calibration. The comparison should later be repeated with out-of-sample evaluation.

**Files:** [step4_physical_equation.py](../scripts/step4_physical_equation.py), [step4_physical_equation.png](../plots/step4_physical_equation.png).

### H11: Aikawa is representative of the national station trend

**Test:** Inspect the Aikawa full-bloom trend plot.

**Result:** Aikawa's trend is approximately **−0.02 days/decade**, essentially flat.

**Decision:** **Rejected as a station-level generalization.** Aikawa is a useful counterexample showing that national consistency does not mean every station has the same trend.

**Files:** [aikawa_trend.png](../plots/aikawa_trend.png).

### H12: The sparsest station can support a strong trend conclusion

**Test:** Inspect Yonaguni Island, with $n = 16$ observations.

**Result:** The plot is highly variable and the trend estimate is low-power.

**Decision:** **Rejected.** Sparse station results are descriptive only and should not carry the main conclusion.

**Files:** [sparse_trend.png](../plots/sparse_trend.png).

### H13: A canonical station-year table can provide one consistent input for later models

**Test:** Parse the JMA first- and full-bloom files once, normalize bloom DOY, calculate duration from actual datetimes, attach species flags and official coordinates, and validate station-year uniqueness.

**Result:** The canonical table contains **7,446 rows across 102 stations**, with zero duplicate station-year rows and zero negative datetime durations. There are **5,674** row-level eligible observations and **90** stations with at least 15 eligible observations for trend analysis. Eleven stations have no coordinate entry because the official main coordinate table contains 91 stations and excludes non-main species or special cases.

**Decision:** **Supported.** The shared table is suitable as the input layer for the next weather and physical-model experiments. Coordinate completeness must still be checked separately for analyses that include excluded species.

**Files:** [build_station_year_table.py](../scripts/build_station_year_table.py), [station_year_phenology.csv](../data/station_year_phenology.csv), [station_year_validation.txt](../data/station_year_validation.txt).

### H14: The current source data are complete and error-free for every station-year

**Test:** Compare the first- and full-bloom source tables cell by cell, audit raw date parsing, check station-year uniqueness, inspect duration ranges, verify coordinates and recompute Kyoto sample counts from the NOAA source files.

**Result:** The JMA files have the same 102 stations and 1953-2025 year columns, with no duplicate source rows or unparseable dates. They differ in 175 station-year cells where one bloom stage is recorded and the other is missing. These are expected partial observations and are excluded from paired analyses. The canonical table has 7,446 unique station-year rows, 6,116 paired bloom records, zero negative durations and one same-day record: Asahikawa 2012, Sargent cherry, both dates May 2. The 91-station coordinate table is complete for every main-analysis eligible station; the 11 missing-coordinate stations are excluded species or Kutchan. Kyoto contains 785 valid flower dates, 125 observed temperature records and 118 overlapping observed-temperature/bloom years, matching the main analysis.

**Decision:** **Partly rejected, dataset usable with explicit missingness flags.** The data are structurally sound for the main paired analyses, but not complete for every station-year. The one zero-duration record is retained and flagged rather than silently changed. Models must state their paired-data requirements and sample sizes.

**Files:** [build_station_year_table.py](../scripts/build_station_year_table.py), [station_year_validation.txt](../data/station_year_validation.txt), [sakura_first_bloom_dates.csv](../data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv), [sakura_full_bloom_dates.csv](../data/JMA-kaggle_dataest/sakura_full_bloom_dates.csv), [kyoto2010flower.txt](../data/kyoto2010flower.txt), [kyoto2010temp.txt](../data/kyoto2010temp.txt).

### H15: The regional duration-temperature pattern survives expanded weather coverage

**Test:** Expand the station weather set from 8 to 20 planned stations, using corrected JMA coordinates and the canonical station-year phenology table. Fit full-bloom DOY against March temperature and duration against mean February-March temperature.

**Result:** Weather data were retrieved for 19 stations, covering 1,301 joined station-years from 1953-2024 with no duplicate rows or missing February/March values. Miyazaki could not be retrieved because the Open-Meteo request failed temporarily. Thirteen of 19 station duration slopes are positive and six are negative. A simple exploratory regression of station-level duration slopes against latitude is negative with $R^2 \approx 0.715$.

**Decision:** **Promising but unresolved.** The expanded result supports the regional hypothesis more clearly than the original eight-station sample, but station-level slopes are correlated evidence, not independent observations. The result needs JMA temperature data or a larger consistently sourced weather dataset and a joint model with spatial dependence.

**Files:** [fetch_temperatures.py](../scripts/fetch_temperatures.py), [build_station_weather_table.py](../scripts/build_station_weather_table.py), [jma_temperature_sensitivity.py](../scripts/jma_temperature_sensitivity.py), [jma_temperatures.csv](../data/jma_temperatures.csv), [station_year_weather.csv](../data/station_year_weather.csv), [station_temperature_sensitivity.csv](../data/station_temperature_sensitivity.csv), [temperature_sensitivity.png](../plots/temperature_sensitivity.png).

### H16: A simple station restoring-force model explains annual bloom dynamics

**Test:** Estimate $d(DOY)/dt$ with `numpy.gradient` using actual observation years, then fit $d(DOY)/dt = -k DOY + c$ for Wakkanai, Kagoshima, Matsumoto and Kyoto.

**Result:** The fits were weak, with $R^2$ values **0.0027, 0.0001, 0.0017 and 0.0010**. The estimated $k$ values were **0.0322, 0.0074, -0.0284 and 0.0203 per year**, with confidence intervals spanning zero. Equilibrium estimates had extremely wide intervals.

**Decision:** **Not supported as a useful raw annual station model.** The phase-space figure remains diagnostic, but annual bloom DOY is dominated by external forcing and noise rather than a simple autonomous restoring force.

**Files:** [station_physical_analysis.py](../scripts/station_physical_analysis.py), [station_restoring_force.csv](../data/station_restoring_force.csv), [station_phase_space_selected.png](../plots/station_phase_space_selected.png).

### H17: The simple 400-degree model beats the linear model on a proper held-out split

**Test:** Use base temperature $0^\circ$C, February 1 start and a fixed 400 degree-day threshold. Compare it with a linear Feb-March temperature model using train years $\leq 1990$ and test years $>1990$.

**Result:** Degree-day RMSE is **4.6820 days in-sample** and **3.6015 days out-of-sample**. The linear model is **3.1264 days in-sample** and **4.2782 days out-of-sample**. Temperatures are Open-Meteo archive data, not JMA observed temperatures.

**Decision:** **Inconclusive but honestly validated.** The fixed degree-day model has lower test RMSE on this split but is not proven generally superior.

**Files:** [station_physical_analysis.py](../scripts/station_physical_analysis.py), [step4_physical_equation.png](../plots/step4_physical_equation.png).

### H18: The reference tipping-point model can be transferred directly to cherry bloom data

**Test:** Compare the supplied Chaos paper's time-dependent logistic/tipping framework with the available annual bloom observations and the station restoring-force experiment.

**Result:** The paper provides useful concepts: state variables, external forcing, moving equilibria, relaxation and parameter-rate effects. However, the cherry data currently show no evidence of multiple equilibria, basin boundaries or tipping. The raw annual restoring-force fits for four stations had $R^2 < 0.003$ and $k$ confidence intervals spanning zero.

**Decision:** **Not directly transferable as a tipping-point claim.** Use the paper to motivate a simple temperature-forced moving-equilibrium model as a future exploratory comparison, not to claim that cherry flowering has already demonstrated a climatic tipping point.

**Files:** [reference_paper_notes.md](reference_paper_notes.md), [jb_etal_chaos_tippingpts.pdf](jb_etal_chaos_tippingpts.pdf), [station_physical_analysis.py](../scripts/station_physical_analysis.py), [station_restoring_force.csv](../data/station_restoring_force.csv).

### H19: A temperature-forced moving-equilibrium model improves station dynamics

**Test:** Fit the simple lagged model

$$
D_{s,t} = a_s + \phi_sD_{s,t-1} + \beta_sT_{s,t} + \gamma_st + e_{s,t}
$$

using only consecutive years, training through 1990 and testing after 1990. Here $\phi_s$ is interpreted as a persistence parameter, not as proof of a stable dynamical equilibrium.

**Result:** All 19 stations produced fits. The median point estimate of the relaxation rate $1-\phi$ is **0.8859 per year**; 18 of 19 relaxation confidence intervals include zero. The median held-out RMSE is **4.4132 days**, compared with **4.5232 days** for the same-split station-specific temperature baseline. The moving-equilibrium model improves test RMSE at 10 of 19 stations. Kyoto has test RMSE **3.0256 days**, versus **4.2597 days** for its baseline.

**Decision:** **Exploratory only.** The model provides a useful bridge to the reference paper's moving-equilibrium language and is slightly better on median held-out error, but the improvement is not decisive and its parameters are uncertain. One station's interval excludes zero, while the other 18 include zero. No tipping point or regime change is demonstrated.

**Files:** [station_moving_equilibrium.py](../scripts/station_moving_equilibrium.py), [station_moving_equilibrium.csv](../data/station_moving_equilibrium.csv), [station_moving_equilibrium.png](../plots/station_moving_equilibrium.png).

### H20: Official JMA daily temperatures can replace the Open-Meteo weather layer

**Test:** Resolve official JMA station identifiers, collect daily February-March observations with a rate-limited streaming downloader, aggregate them to station-year means, and join them to the canonical phenology table.

**Result:** The JMA layer contains **85,216 daily rows** for 20 stations over 1953-2024 and **1,355 eligible joined station-years**. There are 2,878 of 2,880 expected station-month blocks. The two missing blocks are Nara February and March 1953, which return no daily records from JMA. No downloader failures were recorded.

**Decision:** **Supported and adopted.** JMA daily observed temperatures replace Open-Meteo as the preferred weather input for physical-model and station-temperature analyses. Open-Meteo remains a documented comparison layer.

**Files:** [resolve_jma_daily_stations.py](../scripts/resolve_jma_daily_stations.py), [fetch_jma_daily_streaming.py](../scripts/fetch_jma_daily_streaming.py), [build_jma_weather_table.py](../scripts/build_jma_weather_table.py), [jma_daily_observed_streaming.csv](../data/jma_daily_observed_streaming.csv), [jma_observed_temperatures.csv](../data/jma_observed_temperatures.csv), [station_year_weather_jma.csv](../data/station_year_weather_jma.csv), [jma_weather_validation.txt](../data/jma_weather_validation.txt).

### H21: Official JMA temperatures preserve the regional duration pattern

**Test:** Rerun station temperature regressions using `station_year_weather_jma.csv` rather than Open-Meteo data.

**Result:** JMA duration slopes remain positive in Kyoto (**+1.18**), Fukuoka (**+1.37**) and Kagoshima (**+1.10** days/$^\circ$C), and negative in Aomori (**−0.21**), Akita (**−0.10**) and Wakkanai (**−0.28**). Temperature-bloom slopes remain negative at nearly every station.

**Decision:** **Supported as a regional association, with source-corrected coefficients.**

**Files:** [station_physical_analysis.py](../scripts/station_physical_analysis.py), [station_temperature_sensitivity_jma.csv](../data/station_temperature_sensitivity_jma.csv), [station_year_weather_jma.csv](../data/station_year_weather_jma.csv).

### H22: The fixed 400-degree model is accurate with official JMA daily temperatures

**Test:** Use JMA daily Kyoto observations, base temperature $0^\circ$C, February 1 start, 400 degree-day threshold, and train years $\leq 1990$ versus test years $>1990$.

**Result:** The degree-day model has in-sample RMSE **9.3941 days** and out-of-sample RMSE **7.2938 days**. The matched linear model has **2.3138** and **4.0473 days**, respectively, using 37 paired Kyoto years.

**Decision:** **Rejected as an accurate fixed model.** It remains a transparent mechanistic baseline, not a final physical equation.

**Files:** [jma_degree_day_model.py](../scripts/jma_degree_day_model.py), [kyoto_jma_degree_day_results.csv](../data/kyoto_jma_degree_day_results.csv).

### H23: The moving-equilibrium model is superior with official JMA temperatures

**Test:** Rerun the moving-equilibrium model and its same-split station-specific temperature baseline with JMA weather.

**Result:** Moving-equilibrium median test RMSE is **4.3176 days**, baseline median is **4.0455 days**, and the moving model improves at 9 of 19 stations. All relaxation confidence intervals include zero.

**Decision:** **Rejected as a final superior model.** Retain as exploratory dynamics framing only.

**Files:** [station_moving_equilibrium.py](../scripts/station_moving_equilibrium.py), [station_moving_equilibrium_jma.csv](../data/station_moving_equilibrium_jma.csv), [station_moving_equilibrium_jma.png](../plots/station_moving_equilibrium_jma.png).

### H24: The two latitude coefficients are duplicate calculations

**Test:** Compare the 73-station regression of duration trend against latitude with the separate 20-station regression of duration-temperature slope against latitude.

**Result:** They use different inputs and are not duplicates. The 73-station duration-trend regression is **−0.1037**, $R^2 = 0.3947$. The 20-station duration-temperature-slope regression is **−0.1175**, 95% CI **[−0.1527, −0.0823]**, $R^2 = 0.7318$.

**Decision:** **Resolved.** Both are exploratory regional associations, but they should be reported as separate analyses with separate tables.

**Files:** [station_duration_slope_latitude_jma.csv](../data/station_duration_slope_latitude_jma.csv), [station_duration_temperature_slope_latitude_jma.csv](../data/station_duration_temperature_slope_latitude_jma.csv), [station_physical_analysis.py](../scripts/station_physical_analysis.py).

### H25: The fixed degree-day RMSE ordering indicates a code bug

**Test:** Recompute the saved JMA degree-day RMSE values directly from [kyoto_jma_degree_day_results.csv](../data/kyoto_jma_degree_day_results.csv), separating fixed degree-day predictions from the linear model fitted only on training years.

**Result:** The reported values reproduce exactly: fixed degree-day RMSE **9.3941** train and **7.2938** test; linear RMSE **2.3138** train and **4.0473** test. The degree-day prediction is fixed and not fitted on the training data, so its test error being lower than its train error is possible by chance and is not, by itself, a bug.

**Decision:** **Resolved, but the model remains weak.** The fixed 400-degree model is not adopted as the final equation because its JMA test error is worse than the linear model.

**Files:** [jma_degree_day_model.py](../scripts/jma_degree_day_model.py), [kyoto_jma_degree_day_results.csv](../data/kyoto_jma_degree_day_results.csv).

### H26: The simple JMA linear temperature equation is the most defensible final model

**Test:** Fit full-bloom DOY against March mean temperature for all 72 Kyoto station-weather years in the official JMA monthly join.

**Result:**

$$
D_{Kyoto} = 119.55 - 2.878T_{March}, \qquad R^2 = 0.720
$$

The slope 95% CI is **[−3.305, −2.450]** days/$^\circ$C. This model is simple, interpretable and supported by independent station-level temperature relationships, but it remains empirical rather than a complete biological process equation.

**Decision:** **Adopt as the project’s final simple physical-response model.** Retain degree-day and moving-equilibrium models as explicitly labelled exploratory comparisons.

**Files:** [station_year_weather_jma.csv](../data/station_year_weather_jma.csv), [station_temperature_sensitivity_jma.csv](../data/station_temperature_sensitivity_jma.csv).

### H27: Apparent phase-space loops depend strongly on smoothing

**Test:** For Kyoto, Wakkanai, Kagoshima and Osaka, analyze first and full bloom separately. Compare cubic smoothing splines with residual budgets of 0, 5, 25 and 100 days-squared per observation against Gaussian kernel smoothers with 3-, 7- and 12-year bandwidths. Derivatives use actual year spacing; annual finite differences are shown as a noisy reference. The script reports fit error, scaled endpoint distance, state-direction reversals and distance from the `s/n=25` spline path.

**Result:** Across these four stations, exact-interpolation splines (`s/n=0`) had a median of 45.5 first-bloom and 46.5 full-bloom direction reversals. At `s/n=25`, the medians fell to 2 and 1, respectively; `s/n=100` gave the same median fit error and reversal counts. Gaussian smoothers with 7-year bandwidth had median reversal counts of 1.5 and 2. Endpoint distances also varied by smoothing choice. Thus, the busy loop geometry is not stable under weak smoothing, while stronger smoothing and the broader kernel estimates yield much simpler paths. This is evidence of smoothing sensitivity, not evidence for or against a biological oscillator.

**Decision:** **Limit-cycle interpretation remains unsubstantiated.** Treat the smooth curves as exploratory phase-space summaries. Continue by separating long-term trends from possible recurrence, then test recurrence in the observations and against independent climate drivers.

**Files:** [phase_space_smoothing_sensitivity.py](../scripts/phase_space_smoothing_sensitivity.py), [phase_space_smoothing_sensitivity.csv](../data/phase_space_smoothing_sensitivity.csv), [station audit](../data/advanced_dynamics_station_audit.csv), [sensitivity plots](../plots/phase_space_smoothing_sensitivity/).

### H28: Detrended annual bloom dates contain candidate periodic peaks, not validated cycles

**Test:** For the same four representative stations, scan sinusoidal fits over periods of 3–30 years in residuals from linear, quadratic and smoothing-spline (`s/n=25`) trend fits. Use actual observation years, retain missing-year gaps, and compare peak periods and the fraction of residual variance explained across detrending methods. The scan is descriptive; it does not calculate a significance level or validate forecasts.

**Result:** Most station/stage peak periods are similar across the three detrending choices, but the strongest candidate explains only about 10–18% of the detrended variance. Wakkanai first bloom is especially trend-sensitive: the linear detrend's largest peak is at the 30-year search boundary, while quadratic and spline detrending peak near 6.7 years. A peak at the boundary is unresolved by this record. The other peaks are exploratory candidates only; no correction for searching many periods or autocorrelation-aware null test has been applied.

**Decision:** **No validated periodic component established.** These results prioritize follow-up recurrence and climate-driver tests, rather than support a limit-cycle claim. Candidate periods should not be reported as estimated biological cycles at this stage.

**Files:** [phase_space_oscillation_screen.py](../scripts/phase_space_oscillation_screen.py), [phase_space_oscillation_screen.csv](../data/phase_space_oscillation_screen.csv), [screen plots](../plots/phase_space_oscillation_screen/).

### H29: Smoothed phase-space paths show repeatable closed cycles

**Test:** For the same four stations, measure start-to-end distance relative to total path length, closest phase-state returns separated by at least eight years, and direction agreement at returns. Apply a prespecified 0.10 scaled-distance threshold to raw finite-difference, spline (`s/n=25`) and Gaussian-kernel (`h=7`) paths. Also compare bloom-date anomalies with matched JMA February-March temperature anomalies after removing linear trends.

**Result:** The median endpoint-distance/path-length ratio is **0.418** for spline paths and **0.328** for Gaussian paths; smaller values indicate closer endpoint return. The smoother paths therefore do not consistently close. Some individual smooth paths have close, similarly directed returns, but these occur in only a subset of station/stage/method combinations. The raw finite-difference paths produce many close pairs, but are jagged and yield overlapping pair counts that should not be interpreted as independent cycles. In the matched climate comparison, the median linear-detrended bloom-temperature correlation is **−0.538** across the eight station/stage pairs; this is descriptive co-variation, not evidence for a periodic driver response.

**Decision:** **No repeatable closed orbit established.** Endpoint proximity and close state returns vary with representation, while raw derivative paths are noisy. The temperature plane supports the already observed inverse bloom-temperature relationship but does not demonstrate a recurring forced cycle.

**Files:** [phase_space_recurrence_audit.py](../scripts/phase_space_recurrence_audit.py), [phase_space_recurrence_audit.csv](../data/phase_space_recurrence_audit.csv), [recurrence plots](../plots/phase_space_recurrence_audit/).

### H30: Periodic models improve held-out bloom-date predictions

**Test:** Compare temperature-only, trend-only, trend-plus-temperature, training-selected trend/temperature/periodic, and one-step AR(1)-plus-trend-plus-temperature models. Use the same JMA-matched consecutive-year observations for each model, train through 1990 and test after 1990. Select each periodic model's period from training data only. The AR model uses the previous observed bloom date and is therefore a one-step forecast, not a recursive long-range forecast.

**Result:** Across eight station/stage pairs, median test RMSE was **4.195 days** for temperature only, **6.098** for trend only, **4.502** for trend plus temperature, **4.823** for trend, temperature and a selected period, and **4.446** for one-step AR plus trend and temperature. The periodic model beat temperature only at **1 of 8** pairs. AR beat temperature only at 4 of 8 pairs, but had higher median error. Each test set had 34 years; training samples ranged from 26 to 37 years because the comparison requires consecutive matched observations.

**Decision:** **No held-out evidence that a periodic bloom component improves prediction.** Temperature-only remains the strongest median baseline in this small representative set. The result is exploratory, with four stations and one temporal split; the periodic search is not evidence for an autonomous limit cycle.

**Files:** [validate_recurrence_models.py](../scripts/validate_recurrence_models.py), [holdout scores](../data/recurrence_model_holdout_scores.csv), [test predictions](../data/recurrence_model_holdout_predictions.csv), [prediction plots](../plots/recurrence_model_holdout/).

### H31: Do Wakkanai's loop-like phase paths generalize across well-sampled stations?

**Test:** Expand the teammate-style date-versus-year and derivative-versus-state plots to every station with at least 60 shared first/full-bloom observation years. Compare spline residual settings $s/n=5,25,100$ with a seven-year Gaussian smoother. Select stations by coverage rather than visual appearance. Compute endpoint-distance/path-length ratios on common station-stage scales defined by the observed bloom-date and annual finite-difference ranges.

**Result:** The criterion selected 52 stations (104 stage series). Median endpoint-distance/path-length ratios were 0.562 for $s/n=25$ (0.479 first bloom; 0.628 full bloom), 0.577 for $s/n=100$, and 0.706 for the seven-year Gaussian smoother. The $s/n=5$ median was 0.022, but these paths were much more convoluted; low endpoint/path-length ratios alone can reward long, wiggly paths. Wakkanai's $s/n=25$ ratios were 0.466 and 0.533 for first and full bloom, and the seven-year-kernel ratios were 0.595 and 0.830. Thus Wakkanai is not a robustly closed-cycle exception; phase geometry and apparent closure vary with smoothing. Forty-eight of the 52 stations have no explicit species note, limiting biological interpretation.

**Decision:** **No broad evidence of robust phase-path closure from this descriptive expansion.** Smoothing sensitivity persists across the larger coverage-selected sample. These geometry summaries do not establish recurrence, an attracting orbit, or a climate-adjusted signal; proceed to the autocorrelation-aware recurrence test in the proposed plan.

**Files:** [expanded audit script](../scripts/expanded_phase_space_audit.py), [metrics](../data/expanded_phase_space_audit.csv), [52 station plots](../plots/expanded_phase_space_audit/).

## Important Data and Analysis Decisions

- Use actual datetime subtraction for duration, especially for Taiwan cherry dates crossing the New Year.
- Use a leap-year-normalized DOY for bloom-date comparisons.
- Exclude Taiwan cherry and Kurile cherry from the main Yoshino/Sargent comparison.
- Exclude Kutchan because the observed species changed in 1995.
- Treat Not stated as Yoshino only as a documented working assumption until confirmed from the source metadata.
- Use official JMA coordinates rather than general geocoding.
- Use observed Kyoto temperatures only for temperature inference.
- Report station medians, ranges and directional shares because stations are spatially correlated.
- Keep thermal-sum modelling separate from the descriptive trend analysis until it is calibrated and evaluated out of sample.

## Current Open Questions

1. Does the regional duration pattern remain after using JMA monthly temperatures for a larger set of stations?
2. Does a spatial or hierarchical model explain duration better than separate station regressions?
3. What species does the source label `Not stated` actually represent?
4. Do the recent Aono Kyoto observations overlap the JMA Kyoto station record?
5. Which thermal-sum threshold, base temperature, starting date and chilling requirement work best out of sample?
6. Does the duration result survive additional windows and station-history controls?
7. Can all final analyses be assembled into one reproducible pipeline without legacy scripts?
8. Does a calibrated degree-day model improve held-out bloom-date predictions over the current linear baseline?
9. Does the regional duration-temperature result remain after adding Miyazaki and using a joint spatial model?
10. Can a simple temperature-forced moving-equilibrium model improve held-out predictions without requiring a tipping-point claim?
11. Does the moving-equilibrium model outperform a same-split station-specific temperature baseline?

## Update Protocol

When a substantial new analysis is completed:

1. Add a new hypothesis entry with the next `H` number, or update an existing hypothesis if it directly tests the same claim.
2. Record the exact data period, sample size and model used.
3. Give the numerical result and distinguish association from causation.
4. State whether the hypothesis was supported, rejected or left unresolved.
5. Link the script, data file and plot.
6. Update the open-question list and the project summary if the main conclusion changes.

## Log History

- **2026-09-21:** Created the research log and recorded the Kyoto circularity correction, station trend results, coordinate correction, latitude analysis, temperature sensitivity, thermal-sum test, station counterexamples and multi-window robustness results.
- **2026-09-21:** Built and validated the canonical station-year phenology table as the first experiment in the research architecture.
- **2026-10-01:** Completed the official JMA daily weather layer, reran the temperature and dynamics models, resolved the separate latitude regressions, adopted the simple JMA Kyoto temperature-response equation, and created the next-chat handoff.
- **2026-10-03:** Audited coverage for the 102 advanced-dynamics stations and completed a four-station smoothing-sensitivity comparison for first and full bloom.
- **2026-10-03:** Compared candidate periodic components after three detrending methods for first and full bloom at the four representative stations.
- **2026-10-03:** Audited endpoint closure, separated phase-state returns and the bloom-temperature anomaly plane for the four representative stations.
- **2026-10-03:** Compared trend, JMA temperature, periodic and one-step AR candidates on matched held-out years for first and full bloom at the four representative stations.

### H32: No climate-adjusted period survives multiplicity correction

**Test:** At 20 JMA-matched stations, analyze first and full bloom separately (40 station-stage series). Regress out linear trend and February--March temperature, scan periods from 3 years to the maximum allowing at least three repetitions, and compare the maximum scan statistic with an irregular-gap AR(1) null (1,999 Monte Carlo draws per series). Apply Holm correction over all 40 tests.

**Result:** No series is significant after Holm correction. The smallest raw maximum-scan p-values include Osaka full bloom ($p=0.031$) and Aomori first bloom ($p=0.073$); the selected peaks do not replicate across sites. Periods above roughly 24 years are not evaluated because they would have fewer than three repetitions in these records.

**Decision:** No climate-adjusted recurring component is established by this screen. A nonsignificant result does not prove that all periodic behavior is absent.

**Files:** [climate_adjusted_recurrence_test.py](../scripts/climate_adjusted_recurrence_test.py), [scores](../data/climate_adjusted_recurrence_test.csv), [summary plot](../plots/climate_adjusted_recurrence_summary.png).

### H33: Daily-mean chilling and forcing candidates are exploratory

**Test:** Use November--May JMA daily observations for eight stations and 72 complete seasons per station. Compare first-bloom predictions from a February-start degree-day threshold and a sequential candidate that counts days with daily mean temperature from 0 to 7 C before accumulating forcing. Tune each station's thresholds in sample; interpret the chill count as a proxy, not chill hours.

**Result:** In-sample, the sequential chill term usually selected a zero or small requirement and made little difference to forcing-only fit. The daily-mean proxy is biologically crude, species labels are incomplete, and in-sample threshold selection is not evidence of predictive improvement.

**Decision:** Do not adopt this as a validated physiological model. Carry the candidates into held-out tests and compare with the empirical temperature baseline.

**Files:** [candidate script](../scripts/jma_chill_forcing_candidates.py), [candidate scores](../data/jma_chill_forcing_candidates.csv), [predictions](../data/jma_chill_forcing_candidate_predictions.csv), [plot](../plots/jma_chill_forcing_candidates.png), [seasonal JMA extension](../data/jma_daily_seasonal_extension.csv).

### H34: Thermal-threshold models transfer poorly across stations

**Test:** Compare first-bloom models in three expanding chronological holdouts (training through 1980, 1990, and 2005; 23 station-window comparisons) and leave-one-station-out validation across eight stations. Thresholds are selected on training data only. The pooled station holdouts include temperature-only and temperature-plus-latitude baselines.

**Result:** Median chronological RMSE was 3.59 days for station-specific February--March temperature, 2.48 for forcing only, and 2.48 for sequential chill plus forcing. Forcing beat the temperature baseline in 17/23 windows; the sequential model did so in 16/23. Sequential chilling beat forcing in 5 windows, lost in 5, and tied in 13. In leave-one-station-out tests, median RMSE was 7.28 days for pooled temperature, 7.14 for pooled temperature plus latitude, and 9.08 for both forcing-only and sequential chilling plus forcing.

**Decision:** The chronological comparison suggests a possible within-station benefit from a tuned thermal threshold, but the cross-station result does not generalize. The chill proxy adds no consistent value. Keep the station-specific temperature regression as the reliable baseline and treat the physical candidates as exploratory.

**Files:** [validation script](../scripts/validate_chill_forcing_models.py), [scores](../data/jma_chill_forcing_validation_scores.csv), [predictions](../data/jma_chill_forcing_validation_predictions.csv), [plot](../plots/jma_chill_forcing_validation.png).

### H35: Expanded five-step follow-up does not support a limit-cycle claim

**Synthesis:** Across 52 coverage-selected stations, phase-path closure metrics depend on smoothing; climate-adjusted periods do not survive a multiple-test correction; and a daily-mean chill/forcing model does not transfer well to stations excluded from fitting. The smooth curves remain visually informative but do not demonstrate recurrent or attracting dynamics.

**Evidence threshold:** Reconsider a recurrent-cycle claim only if it survives prespecified smoothing choices, autocorrelation-aware period-search correction, replication across enough independent station records, and held-out predictive comparison. An attracting autonomous cycle additionally needs state-variable or perturbation evidence unavailable in these annual observations.

**Decision:** No robust limit cycle has been established. This is a limit on the current evidence, not proof that biological periodicity is impossible.

### 2026-10-16 continuation: weather-distribution and environmental features

**Data state.** The Open-Meteo multivariable seasonal extract currently contains 275,076 station-days for 18 of the 20 JMA stations (1953--2024). Kagoshima and Shizuoka are missing. The feature table was regenerated from that current extract and contains 1,459 station-years × 142 columns; 1,395 have phenology records and 1,373 pass the existing main-analysis eligibility flag. Eighteen stations have min/max/humidity/etc. features; all 20 retain JMA-mean-only features. The `pre_bloom` window endpoint was changed to use each station's 1954--1990 median first-bloom date, avoiding use of the full outcome period to define the window.

**Exploratory partial-correlation screen.** `screen_temperature_distribution_partial_correlations.py` residualizes each outcome and candidate feature against station fixed effects, year fixed effects, and pre-bloom mean temperature. At 20 stations, pre-bloom daily-temperature variability (`T_std`) has partial r = −0.13 for first bloom and −0.21 for full bloom; mean absolute day-to-day change has partial r = −0.19/−0.21. At 18 stations, humidity has partial r = +0.25/+0.29, while sunshine has partial r = −0.13/−0.18. These signs are exploratory only: there is no multiple-testing correction or held-out validation, and humidity/sunshine/DTR are from Open-Meteo grid data not validated against JMA measurements. Results are in `data/temp_distribution_partial_correlations.csv`.

**Chilling/forcing status.** An additional direct-optimization prototype, `fit_chill_force_model.py`, was interrupted after preliminary runs produced implausibly large errors for some forcing-only candidates. It is flagged as unvalidated and not used. Its Gaussian temperature proxy is not a Dynamic Model implementation. The prior leakage-controlled validation remains the usable result: median chronological fold RMSE 2.48 days for forcing-only and sequential chill+forcing (tied); LOSO medians 9.08 days for both, versus 7.14 for pooled February--March temperature plus latitude. The simple chill proxy added no transfer benefit.

**Geography audit.** Elevation values in `station_geography.csv` are Open-Meteo grid metadata for 18 stations; Kagoshima and Shizuoka remain missing. The coastline waypoint trace was found to pass inland near Kyoto, so coast distance and coastal class are now blanked in the output; rough waypoint values are explicitly marked unsuitable for inference. No Kuroshio/SST index is present. A vetted coastline dataset and an ocean-current/SST series are still required before testing coastal or Kuroshio mechanisms.

### H36: Distribution features show small predictive gains, pending independent confirmation

**Test:** Compare a station-specific February--March mean-temperature regression with seven single-feature augmentations and JMA-only/all-feature groups. The chronological split trains through 2005 and tests 2006--2024; LOSO pools the other stations with latitude. The current analysis includes 20 stations, with 16--18 available for models requiring Open-Meteo variables. Paired station-level bootstrap intervals compare each model and baseline on their common station-years.

**Result:** Chronological median station RMSE was 4.14/4.13 days for the baseline (first/full bloom). The best single feature by that measure was pre-bloom humidity at 3.74/3.96 days; the JMA-only group was 3.92/4.25. In paired pooled-error bootstrap comparisons, pre-bloom day-to-day temperature change improved first bloom by 0.21 days (95% interval 0.12--0.33), humidity by 0.29 (0.06--0.67), and the JMA group by 0.22 (0.01--0.47); for full bloom, humidity improved by 0.40 (0.05--0.86), among other small nominal gains. In LOSO, JMA-only features had lower median station RMSE than baseline (4.20/4.53 vs 4.47/4.84), while the all-feature point estimate improved more (3.67/4.21) but its paired bootstrap interval included zero. The number of evaluable stations differs for Open-Meteo features.

**Limitations and decision:** Candidates were nominated using an exploratory screen of the full record, including chronological test years. These are exploratory holdout comparisons, not an untouched confirmatory test. The many nominal intervals are not multiplicity-adjusted, and Open-Meteo humidity/sunshine/DTR have not yet been validated against JMA. The evidence suggests small gains may exist, especially for JMA-derived temperature-distribution features, but does not establish a generally improved predictor. Validate weather variables against JMA and freeze a compact feature set before a new confirmatory temporal split.

**Files:** [validation script](../scripts/validate_temp_distribution_models.py), [scores](../data/temp_dist_model_scores.csv), [predictions](../data/temp_dist_model_predictions.csv), [paired bootstrap summary](../data/temp_dist_model_summary.csv).

### H37: Broad chill/forcing grid is exploratory and does not validate a chilling benefit

**Test:** Sweep 168 fixed configurations combining degree-day or Q10 forcing with calendar starts, a simple chill-day proxy, or a Utah chill-unit proxy. Use the 20-station November--May JMA data (1,378 station-seasons) and chronological plus leave-one-station-out evaluation. Curves are cached, and test years with no threshold passage are scored at June 1 rather than omitted.

**Result:** Choosing the best configuration from the same reported holdouts gives LOSO median station RMSE of 4.85/3.94 days for first/full bloom for chill-day candidates, versus best force-only values of 5.12/5.05. But this compares the post-hoc winners from 168 settings, with no nested selection, so the apparent improvement is optimistically biased. Chronological top scores are especially misleading: the raw best is 2.05/2.21 days on only 6 stations; among configurations with at least 15 stations, the lowest medians are 4.34/3.71 days on 17 stations. These are not a prespecified confirmatory comparison. The simple chill-days rule also accumulates more chill the colder it gets and is not a validated species-specific model.

**Decision:** Retain the earlier leakage-controlled result (H34) as the interpretable evidence: the simple chilling term did not improve transfer over forcing-only, and both performed worse than the temperature-plus-latitude baseline in LOSO. Do not infer a chilling benefit from the grid winners. A defensible follow-up would select model settings entirely within training data and compare only a small prespecified set against the linear baseline on an untouched temporal period.

**Files:** [grid script](../scripts/fit_chill_force_grid.py), [scores](../data/chill_force_grid_scores.csv), [predictions](../data/chill_force_grid_predictions.csv).

### H38: Training-only selection of JMA temperature-distribution features gives small, mixed gains

**Test:** Use four JMA-derived pre-bloom distribution features in a rolling-origin, nested selection. For each stage and outer fold, select the best candidate (baseline, one feature, or the four-feature group) using only an earlier inner period, refit on all outer-training years, and score on three non-overlapping test periods: 1981--1990, 1991--2005, and 2006--2024. Baseline and selected model use the same complete-case station-years within each fold.

**Result:** The selected model improved median station RMSE in all three first-bloom periods: 3.51 to 3.36, 3.24 to 3.14, and 4.14 to 3.92 days. For full bloom it selected a warm-spell feature in the first period (3.56 to 3.67), the baseline in the second (3.52 unchanged), and a warm-spell feature in the last (4.13 to 4.07). Paired station-bootstrap intervals for the median station-RMSE difference span zero in most comparisons. The chosen feature changes by period, and the gains are small.

**Decision:** JMA mean-temperature distribution summaries may add modest predictive information, but this is not a stable physical response law and does not establish a strong improvement. These folds reduce leakage from feature selection; the candidate pool was still motivated by an earlier full-record exploratory screen. See the scores, per-fold predictions, and summary files.

**Files:** [nested validation script](../scripts/validate_temp_distribution_nested.py), [scores](../data/temp_dist_nested_scores.csv), [predictions](../data/temp_dist_nested_predictions.csv), [summary](../data/temp_dist_nested_summary.csv).

### H39: Open-Meteo maximum temperature is a repeated nested predictor; other environmental features are inconclusive

**Test:** On the common 18-station multivariable-weather subset (1,198 station-years), extend the same nested rolling-origin design to 15 features: JMA mean-temperature summaries; Open-Meteo minimum/maximum temperature, DTR, and frost counts; humidity, pressure, sunshine; and pre-bloom precipitation total/wet-day count. Candidate selection is inside the earlier training window. All candidate and baseline predictions use the same complete-case station-years. Precipitation summaries use the same 31-day climatological pre-bloom window; wet days are defined as at least 1 mm.

**Result:** Open-Meteo maximum temperature was selected in four of six stage/fold comparisons and minimum temperature in one. For first bloom, median station RMSE changed from 3.51 to 3.13 days (1981--1990), 3.17 to 3.16 (1991--2005, precipitation selected), and 3.94 to 3.03 (2006--2024). For full bloom it changed from 3.56 to 3.44 (minimum temperature), 3.31 to 2.62, and 3.99 to 3.33 (maximum temperature). Paired station-bootstrap intervals were broad; only the last first-bloom and last full-bloom comparisons clearly excluded zero. Humidity, pressure, and sunshine were not selected; precipitation was selected once but provided virtually no outer-fold gain.

**Limitations and decision:** This is promising evidence that the daily temperature distribution, especially its maximum, may carry information beyond the JMA February--March mean. It remains exploratory: the candidate pool was informed by prior full-record screening; there are only 16--18 test stations; and Open-Meteo daily max/min have not been validated against JMA station observations. The project’s official daily file currently stores JMA daily mean temperature only. JMA’s archive offers daily maximum and minimum temperature observations, but retrieving the historical station-month series requires a separate substantial request. Validate the grid Tmax/Tmin against JMA before making a biological claim. No direct JMA comparison exists for the Open-Meteo humidity/pressure/sunshine variables in the current files.

**Files:** [nested environmental validation script](../scripts/validate_env_distribution_nested.py), [scores](../data/env_dist_nested_scores.csv), [predictions](../data/env_dist_nested_predictions.csv), [summary](../data/env_dist_nested_summary.csv), [weather-source validation summary](../data/weather_source_daily_validation_summary.csv).

### H40: File audit narrows the proposed JMA max/min fetch

**Audit:** The workspace currently contains 85 Python scripts and 117 CSV files. Most CSVs are derived scores, predictions, bootstrap samples, or intermediate tables rather than independent source data. A practical file map and current working set are in `docs/project_file_audit.md`.

**Correction to earlier data notes:** The current Open-Meteo multivariable file has 20 sites, while only 18 have complete pre-bloom Tmax/Tmin features and enter the nested environmental screen. The JMA max/min output is already partially populated. Its manifest grew during this audit; at the latest read it contained 620 completed keys (Wakkanai 504, Asahikawa 116), so a fetch appears to be in progress. The default fetch script would request 10,080 station-month pages (20 sites × 72 years × 7 months), not the previously stated 9,072. I did not start or stop the fetch.

**Decision:** A JMA comparison limited to the 31-day pre-bloom feature windows is estimated at 2,432 station-month pages for 1954--2024 or 1,165 for 1991--2024 across the 18 feature-covered sites. The live manifest is changing, so a remaining-request count is not stable. The current script does not support the targeted schedule. Do not start another fetch; decide the validation period and narrow the request logic before any future run. See `docs/data_inventory.md` and `docs/research_roadmap.md` for the corrected scope.

### H41: JMA extrema show Open-Meteo offsets; observed Tmax improves later nested folds

**Data and coverage:** The resumed JMA download completed 10,078 of 10,080 requested station-months across 20 stations. The two remaining failures are Matsue March 1953 and December 1954; neither intersects the 1954--2024 pre-bloom windows. The initially relevant failure, Matsue April 1954, was retried successfully. The direct comparison uses 1,278 station-years across all 18 sites with complete pre-bloom features.

**Source agreement:** Bias is JMA minus Open-Meteo. In the 31-day pre-bloom windows, Tmax had +1.78 C mean bias, 2.13 C MAE, 2.61 C RMSE, and daily correlation 0.906 (39,584 paired days). Tmin had +0.62 C bias, 1.64 C MAE, 2.13 C RMSE, and correlation 0.852 (39,599 days). Across station-years, the JMA/Open-Meteo pre-bloom feature correlations were 0.885 for Tmax and 0.827 for Tmin. Frost-day counts (Tmin <0 C) differed by -1.39 days on average (JMA minus Open-Meteo), with 3.20-day MAE and 4.46-day RMSE. Biases vary by station: median station Tmax bias was +1.55 C (range +0.60 to +3.69 C); median Tmin bias was +0.82 C (range -2.55 to +2.03 C). Open-Meteo extrema are therefore not interchangeable with JMA observations without calibration.

**Nested prediction:** Add four JMA features (pre-bloom mean Tmax, mean Tmin, DTR, and frost days) and their four Open-Meteo counterparts to the same chronological inner-selection protocol, using a common 18-station, 1,198 station-year panel. JMA Tmax was selected in all four later-period stage/fold comparisons. First-bloom median station RMSE fell from 3.17 to 2.32 days in 1991--2005 (paired station-bootstrap difference -0.46 days, 95% interval [-1.43, -0.14]) and from 3.94 to 2.76 in 2006--2024 (-0.64, [-1.33, -0.23]). Full-bloom RMSE fell from 3.31 to 2.60 in 1991--2005 (-0.57, [-1.76, -0.15]) and from 3.99 to 3.24 in 2006--2024 (-1.27, [-1.65, -0.73]). The early 1981--1990 folds selected Open-Meteo Tmax/Tmin and did not show a clear improvement. These are predictive results for the 18-station panel; they do not establish a causal effect of Tmax.

**Decision:** The direct comparison confirms material station-dependent offsets in Open-Meteo extrema. The nested test supports JMA-observed pre-bloom Tmax as a useful candidate for later-period bloom-date prediction, while the earlier fold does not replicate the gain. Treat this as a promising, period-dependent predictive result. Do not fetch additional extrema for this analysis; move the avenue to synthesis and literature review.

**Files:** [source-validation script](../scripts/validate_jma_extremes_vs_openmeteo.py), [source-validation summary](../data/jma_extremes_validation_summary.csv), [station details](../data/jma_extremes_prebloom_validation_by_station.csv), [station-year pairs](../data/jma_extremes_prebloom_feature_validation.csv), [nested model script](../scripts/validate_jma_extremes_nested.py), [nested scores](../data/jma_extremes_nested_scores.csv), [predictions](../data/jma_extremes_nested_predictions.csv), [summary](../data/jma_extremes_nested_summary.csv).

### H42: Professor's tipping paper read; distinguish its phase fitting from the existing Kyoto transition fit

**Paper read:** *Predicting climatic tipping points* (Chaos 33, 021101, 2023; supplied PDF `jb_etal_chaos_tippingpts.pdf`). Its model is a generalized logistic ODE for fossil-fuel CO2, with time-varying growth rate, carrying capacity, and source/sink term. The authors first smooth the CO2 record, estimate its derivative, and inspect derivative-versus-state curves. They partition the record into growth phases so each phase contains one quadratic peak, fit the logistic parameters within each phase, and combine the phase-specific parameters as step functions. A logistic state variable, equivalently written as a tanh ramp, smooths simultaneous parameter changes at a transition. The paper then analyzes equilibria/manifolds and a rate threshold in that specified dynamical system. Its extrapolation additionally projects parameter trends and adjusts curve parameters for continuity.

**Interpretation:** The user's “multiple smaller curves” description is partly right: the paper fits several phase-specific growth curves/parameter sets. Its main construction is not an arbitrary collection of unrelated local trend curves; the phases share a particular ODE structure and transitions are represented by a common smooth parameter ramp. The tipping conclusion depends on that ODE's equilibria, basins, and saddle-manifold connection, not simply on finding a bend or a better piecewise fit.

**Existing project work:** `scripts/kyoto_transition_models.py` already compares a linear trend, a segmented linear trend, and a smooth logistic transition for Kyoto bloom DOY, a long March-temperature reconstruction, and observed March temperature. It uses the same logistic/tanh transition family, but fits each series separately. For Kyoto bloom, the full-record smooth fit estimates a broad transition (midpoint about 1966, 10–90% duration about 137 years); the segmented optimum is at the lower allowed edge (1885). Those are descriptive in-sample fits, not evidence for a biological tipping point. The current run did not model a time-varying bloom-temperature coefficient. The temperature reconstruction is not independent of bloom; treat its parallel transition as a comparison, not external validation. A direct merge of instrumental March temperature and bloom gives 118 overlapping years (1881--2005), a feasible pilot sample for the next association test.

**Decision / next test:** Do not transplant the CO2 logistic equation or its rate-induced-tipping claim to annual bloom dates. Continue the paper-inspired work as a modest regime-change test: compare a constant temperature-response slope with a single smooth time-varying slope in a Kyoto bloom-on-temperature model, alongside a no-temperature trend baseline. Select/estimate the transition within training data, score chronologically held-out years, and report block-aware uncertainty and sensitivity to the temperature window. Check the observed-temperature overlap and sample size first. Interpret any result as a changing statistical association, not tipping or causation. Do not create another script until the existing transition code/data are checked for reuse; ask the user before any new script as requested.

**Gemini-plan data gate:** The supplied `Cherry Phenology Research Plan.md` proposes reconstructing hourly temperatures with Linvill interpolation and calculating chill portions. Its statement that Open-Meteo Tmax is +1.78 °C relative to JMA reverses the comparison: H41 defines bias as JMA minus Open-Meteo, which is +1.78 °C (and +0.62 °C for Tmin). Existing daily JMA Tmax/Tmin make a small feasibility pilot possible without a new broad daily download. However, “gapless synthetic hourly” is still modeled weather, and the Dynamic Model's hourly sensitivity and cultivar thresholds cannot be assumed valid from annual bloom dates alone. No observed-hourly dataset is currently present in the project inventory. Before building that model, identify a small observed-hourly validation sample and establish its actual coverage. Any large external data request must be surfaced for the user to run; none was started here.

**Status:** Paper read and project direction recorded. No new script, fetch, or model fit was run in this entry. See the next-step update in `research_roadmap.md` and the existing transition results in `data/kyoto_transition_models.csv` and `data/kyoto_transition_bootstrap.csv`.

### H43: Kyoto temperature-slope transition adds no clear held-out gain

**Test:** Extend the existing `kyoto_transition_models.py` rather than add another script. Pair Kyoto full-bloom DOY with instrumental March temperature (118 overlapping years, 1881--2005). Use expanding chronological training cutoffs in 1960, 1970, 1980, and 1990; score each model on all later overlapping years (45, 35, 25, and 15 test years). Compare a linear-time trend, a constant temperature slope plus trend, and a logistic time-varying temperature slope plus trend. The transition midpoint and scale are optimized only on each fold's training years. A five-year moving-block bootstrap compares held-out RMSE for the two temperature models, conditional on their fitted parameters. The test periods overlap, so folds are stability checks rather than independent replications.

**Result:** The constant-temperature model beat trend-only in all four cutoffs. At the 1980 cutoff, test RMSE was 4.66 days for trend only, 2.95 for the constant temperature slope, and 2.94 for the varying slope; MAE was 3.59, 2.44, and 2.50 days. The smooth-minus-constant RMSE block interval was [-0.137, 0.207] days (median +0.008), including zero. Across the 1960, 1970, and 1980 cutoffs, varying-slope RMSE was within 0.04 days of the constant-slope score and all paired intervals included zero. At the 1990 cutoff, the constant-slope model scored 2.15 days versus 4.20 for the varying-slope model; the conditional block interval for the difference was [1.55, 2.69] days. This later fold has only 15 test years. Its transition estimate also moved to the latest allowed training midpoint (1980) and widened to about 59 years, showing instability rather than a stable regime date.

**Interpretation and limits:** March temperature improves Kyoto prediction over a time-trend-only reference in each cutoff. A time-varying slope adds no stable predictive value; in the latest, shortest test period it performs substantially worse. Transition timing/width estimates are sensitive to training cutoff and in some folds hit parameter bounds, so they are weakly identified and should not be interpreted as a tipping point. Intervals condition on fitted models and omit training-fit uncertainty; the folds overlap, only one station is represented, and no alternate temperature window was evaluated. This is an association/prediction result for Kyoto full bloom, not a causal estimate.

**Files:** [extended existing analysis](../scripts/kyoto_transition_models.py), [chronological scores and block interval](../data/kyoto_temperature_slope_transition.csv), [held-out predictions](../data/kyoto_temperature_slope_transition_predictions.csv).

**Status:** This completes the first paper-inspired bloom-response transition test. No new script or external data request was made. The separate hourly-data feasibility gate remains open for the Gemini plan; the annual Kyoto result does not validate hourly chilling models.

### H44: JMA hourly reconstruction check at Kyoto and Kagoshima

**Method and reproducibility:** Added [a small analysis script](../scripts/h44_hourly_reconstruction_check.py) to make the hourly conventions explicit and repeatable. JMA's terminal 00:00 is assigned to the preceding observation day as hour 24. For each 210-day interior season, the 5,040 hourly observations are paired with that day's and the next day's daily JMA extrema. Linvill daytime temperatures use the sine equation and JMA's Stuff--Dale daylength approximation; nighttime cooling uses the logarithmic equation with the next day's Tmin. The comparison curve is piecewise linear, with Tmin one hour before sunrise, Tmax at 14:00 local time, then the next Tmin one hour before sunrise. Chill hours count hourly values in the inclusive 0--7.2 °C range. Hourly metrics compare reconstructed temperatures to observed values; daily-count MAE is averaged over all 210 evaluated days.

**Source coverage and quality:** Each hourly export has 5,088 unique consecutive records from November 1 01:00 through June 1 00:00, with no missing temperatures. Quality code 8 and homogeneity number 1 appear in every record. Daily extrema are available for all 210 interior comparison days at each site.

**Kyoto results:** For 2021--22, the observed hourly chill count is 1,790. Linvill has bias +0.321 °C, MAE 1.090 °C, RMSE 1.538 °C, and correlation 0.9775; it estimates 1,699 chill hours (91 fewer), with daily-count MAE 1.024 hours. The piecewise curve has bias +0.447 °C, MAE 1.102 °C, RMSE 1.453 °C, and correlation 0.9794; it estimates 1,649 chill hours (141 fewer), with daily-count MAE 1.100 hours. For 2022--23, the observed count is 1,465. Linvill scores +0.302/1.159/1.686 °C for bias/MAE/RMSE (r=0.9704), estimates 1,421 chill hours (44 fewer), and has daily-count MAE 0.905 hours. The piecewise curve scores +0.435/1.160/1.573 °C (r=0.9730), estimates 1,359 (106 fewer), and has daily-count MAE 0.990 hours. Both methods have warm hourly bias and undercount observed chill hours in both seasons. The piecewise curve has lower RMSE in both Kyoto seasons; MAE is nearly tied in 2022--23.

**Kagoshima 2022--23:** Observed hourly chill count is 606. Linvill scores bias +0.208 °C, MAE 1.192 °C, RMSE 1.630 °C, and correlation 0.9656; it estimates 652 chill hours (46 more), with daily-count MAE 0.676 hours. The piecewise curve scores +0.342/1.107/1.496 °C (r=0.9672), estimates 546 chill hours (60 fewer), with daily-count MAE 0.781 hours. Here the piecewise method has lower hourly MAE and RMSE, while Linvill has lower daily chill-count MAE. The methods differ in the direction of their total chill-hour error.

**Interpretation and limits:** Recounting the source data corrects the earlier Kyoto observed totals: they are 1,790 and 1,465, not 1,810 and 1,524. Earlier reconstruction statistics are superseded by the reproducible calculation above. This remains two consecutive seasons at Kyoto and one at Kagoshima. It shows that daily-extrema reconstructions can have useful hourly temperature fit yet materially misstate chill-hour totals; neither curve is validated as input for cultivar-specific chill portions or a Dynamic Model. Linvill's source is Linvill (1990), “Calculating Chilling Hours and Chill Units from Daily Maximum and Minimum Temperature Observations,” [HortScience 25(1):14–16](https://journals.ashs.org/downloadpdf/view/journals/hortsci/25/1/article-p14.pdf). Do not infer a biological threshold or broad station generality. Report writing remains deferred.
