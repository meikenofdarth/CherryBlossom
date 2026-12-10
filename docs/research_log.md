# Cherry Blossom Bloom Dynamics: Research Log

This document records the project's workflow, hypotheses, tests, results and decisions. Add a dated entry when a substantial analysis changes what we believe about the data or the research question. Keep exploratory results and rejected hypotheses here rather than deleting them.

## How To Use This Log

For each major analysis, record:

- **Question or hypothesis:** what we expected to find.
- **Test:** data, model and time window used.
- **Result:** the numerical or visual outcome.
- **Decision:** how the result affects the project.
- **Files:** scripts, data and plots used.

The compact current synthesis is in [PROJECT_STATUS.md](PROJECT_STATUS.md). Older summaries are preserved in `../archive/docs/`. This log is the detailed history behind the current status.

Use [research_roadmap.md](research_roadmap.md) for current priorities. The earlier architecture plan is preserved in `../archive/docs/` as historical context.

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

**Files:** [kyoto_master_analysis.py](../archive/scripts/kyoto_master_analysis.py), [kyoto_results.txt](../archive/data/kyoto_results.txt), [step1_doy_vs_year.png](../plots/step1_doy_vs_year.png), [doy_trends_split.png](../plots/doy_trends_split.png).

### H2: Warmer March temperatures are associated with earlier Kyoto bloom

**Test:** Regress Kyoto bloom DOY against March temperature using only the 118 years with observed temperatures.

**Result:** Temperature sensitivity is **−2.99 days per degree Celsius**, 95% CI **[−3.39, −2.60]**, with $R^2 = 0.6623$.

**Decision:** **Strongly supported as an observational association.** It is not a claim that temperature is the only cause.

**Files:** [kyoto_master_analysis.py](../archive/scripts/kyoto_master_analysis.py), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py), [kyoto_results.txt](../archive/data/kyoto_results.txt), [kyoto_observed_doy_vs_temperature.png](../plots/kyoto_observed_doy_vs_temperature.png).

### H3: The original very high Kyoto temperature fit was valid

**Test:** Review the first analysis, which mixed observed temperatures with pre-instrumental temperatures reconstructed partly from bloom dates.

**Result:** The apparently very high fit was circular because bloom dates contributed to the reconstructed temperature predictor.

**Decision:** **Rejected.** Temperature claims use observed-temperature years only. The old mixed-temperature figures are retained as exploratory history but excluded from final evidence.

**Files:** [step2_doy_vs_temp.png](../archive/plots/step2_doy_vs_temp.png), `step2_temp_residuals.png` (not present in the current tree), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py).

### H4: The observed Kyoto temperature model has major residual dependence or an unexplained recent shift

**Test:** Inspect residuals versus year, calculate Durbin-Watson, and test post-1990 residuals.

**Result:** Durbin-Watson is **2.03**. Post-1990 residual mean is **−0.28 days**, with $p = 0.63$.

**Decision:** **No strong evidence found.** The model is not perfect, but these checks do not show strong autocorrelation or a statistically clear recent residual shift.

**Files:** [kyoto_master_analysis.py](../archive/scripts/kyoto_master_analysis.py), [kyoto_corrected_analysis.py](../scripts/kyoto_corrected_analysis.py); `residuals_vs_year_observed.png` is not present in the current `plots/` tree.

### H5: The temperature sensitivity changed after 1950

**Test:** Add a temperature-by-post-1950 interaction to the observed Kyoto regression.

**Result:** Interaction p-value is **0.22**.

**Decision:** **Not supported by this test.** There is no strong evidence that the March-temperature slope changed after 1950.

**Files:** [kyoto_master_analysis.py](../archive/scripts/kyoto_master_analysis.py), [kyoto_results.txt](../archive/data/kyoto_results.txt).

### H6: Most Japanese stations show earlier full bloom

**Test:** Calculate full-bloom trends for JMA stations and repeat them in common windows with at least 40 valid years.

**Result:** In 1961-2010, **98.6%** of Not stated stations and **87.5%** of Sargent stations have negative full-bloom trends. The Not stated median is **−1.27 days/decade** and the Sargent median is **−1.09 days/decade**.

The result is stable across additional windows. For Not stated stations, the negative-trend shares are **98.6%** in 1961-2010, **98.0%** in 1971-2020 and **97.9%** in 1976-2025. The median trends are **−1.27, −1.36 and −1.62 days/decade**.

**Decision:** **Strongly supported as a consistent station-network pattern.** This is reported using station shares and medians, not as 90 independent tests.

**Files:** [jma_deep_checks.py](../archive/scripts/jma_deep_checks.py), [jma_window_robustness.py](../scripts/jma_window_robustness.py), [jma_trend_histogram.py](../scripts/jma_trend_histogram.py), [histogram_full_trends.png](../plots/histogram_full_trends.png).

### H7: Bloom duration has no meaningful geographic structure

**Test:** Compare duration trends across stations, then regress mean bloom date, full-bloom trend and duration trend against latitude for 73 Yoshino-group stations.

**Result:** Duration trends are more negative at higher latitudes. The latitude slope is **−0.104 days/decade per degree**, 95% CI **[−0.134, −0.073]**, with $R^2 = 0.395$. Southern and central stations more often lengthen, while northern stations more often shorten or remain flat.

The national duration median is window-sensitive: Not stated values are **+0.30, +0.24 and +0.10 days/decade** in the three windows above.

**Decision:** **Rejected in its simple national form.** A near-zero national median does not mean duration is spatially uniform. The regional pattern is promising but needs a model that accounts for temperature, latitude, station history and shared weather.

**Files:** [jma_latitude_analysis.py](../scripts/jma_latitude_analysis.py), [jma_window_robustness.py](../scripts/jma_window_robustness.py), [latitude_regressions.png](../plots/latitude_regressions.png), [aikawa_trend.png](../archive/plots/aikawa_trend.png), [sparse_trend.png](../archive/plots/sparse_trend.png).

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

**Files:** [step4_physical_equation.py](../archive/scripts/step4_physical_equation.py), [step4_physical_equation.png](../archive/plots/step4_physical_equation.png).

### H11: Aikawa is representative of the national station trend

**Test:** Inspect the Aikawa full-bloom trend plot.

**Result:** Aikawa's trend is approximately **−0.02 days/decade**, essentially flat.

**Decision:** **Rejected as a station-level generalization.** Aikawa is a useful counterexample showing that national consistency does not mean every station has the same trend.

**Files:** [aikawa_trend.png](../archive/plots/aikawa_trend.png).

### H12: The sparsest station can support a strong trend conclusion

**Test:** Inspect Yonaguni Island, with $n = 16$ observations.

**Result:** The plot is highly variable and the trend estimate is low-power.

**Decision:** **Rejected.** Sparse station results are descriptive only and should not carry the main conclusion.

**Files:** [sparse_trend.png](../archive/plots/sparse_trend.png).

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

**Files:** [station_physical_analysis.py](../archive/scripts/station_physical_analysis.py), [station_restoring_force.csv](../archive/data/station_restoring_force.csv), [station_phase_space_selected.png](../archive/plots/station_phase_space_selected.png).

### H17: The simple 400-degree model beats the linear model on a proper held-out split

**Test:** Use base temperature $0^\circ$C, February 1 start and a fixed 400 degree-day threshold. Compare it with a linear Feb-March temperature model using train years $\leq 1990$ and test years $>1990$.

**Result:** Degree-day RMSE is **4.6820 days in-sample** and **3.6015 days out-of-sample**. The linear model is **3.1264 days in-sample** and **4.2782 days out-of-sample**. Temperatures are Open-Meteo archive data, not JMA observed temperatures.

**Decision:** **Inconclusive but honestly validated.** The fixed degree-day model has lower test RMSE on this split but is not proven generally superior.

**Files:** [station_physical_analysis.py](../archive/scripts/station_physical_analysis.py), [step4_physical_equation.png](../archive/plots/step4_physical_equation.png).

### H18: The reference tipping-point model can be transferred directly to cherry bloom data

**Test:** Compare the supplied Chaos paper's time-dependent logistic/tipping framework with the available annual bloom observations and the station restoring-force experiment.

**Result:** The paper provides useful concepts: state variables, external forcing, moving equilibria, relaxation and parameter-rate effects. However, the cherry data currently show no evidence of multiple equilibria, basin boundaries or tipping. The raw annual restoring-force fits for four stations had $R^2 < 0.003$ and $k$ confidence intervals spanning zero.

**Decision:** **Not directly transferable as a tipping-point claim.** Use the paper to motivate a simple temperature-forced moving-equilibrium model as a future exploratory comparison, not to claim that cherry flowering has already demonstrated a climatic tipping point.

**Files:** [reference_paper_notes.md](reference_paper_notes.md), [jb_etal_chaos_tippingpts.pdf](jb_etal_chaos_tippingpts.pdf), [station_physical_analysis.py](../archive/scripts/station_physical_analysis.py), [station_restoring_force.csv](../archive/data/station_restoring_force.csv).

### H19: A temperature-forced moving-equilibrium model improves station dynamics

**Test:** Fit the simple lagged model

$$
D_{s,t} = a_s + \phi_sD_{s,t-1} + \beta_sT_{s,t} + \gamma_st + e_{s,t}
$$

using only consecutive years, training through 1990 and testing after 1990. Here $\phi_s$ is interpreted as a persistence parameter, not as proof of a stable dynamical equilibrium.

**Result:** All 19 stations produced fits. The median point estimate of the relaxation rate $1-\phi$ is **0.8859 per year**; 18 of 19 relaxation confidence intervals include zero. The median held-out RMSE is **4.4132 days**, compared with **4.5232 days** for the same-split station-specific temperature baseline. The moving-equilibrium model improves test RMSE at 10 of 19 stations. Kyoto has test RMSE **3.0256 days**, versus **4.2597 days** for its baseline.

**Decision:** **Exploratory only.** The model provides a useful bridge to the reference paper's moving-equilibrium language and is slightly better on median held-out error, but the improvement is not decisive and its parameters are uncertain. One station's interval excludes zero, while the other 18 include zero. No tipping point or regime change is demonstrated.

**Files:** [station_moving_equilibrium.py](../archive/scripts/station_moving_equilibrium.py), [station_moving_equilibrium.csv](../archive/data/station_moving_equilibrium.csv), [station_moving_equilibrium.png](../archive/plots/station_moving_equilibrium.png).

### H20: Official JMA daily temperatures can replace the Open-Meteo weather layer

**Test:** Resolve official JMA station identifiers, collect daily February-March observations with a rate-limited streaming downloader, aggregate them to station-year means, and join them to the canonical phenology table.

**Result:** The JMA layer contains **85,216 daily rows** for 20 stations over 1953-2024 and **1,355 eligible joined station-years**. There are 2,878 of 2,880 expected station-month blocks. The two missing blocks are Nara February and March 1953, which return no daily records from JMA. No downloader failures were recorded.

**Decision:** **Supported and adopted.** JMA daily observed temperatures replace Open-Meteo as the preferred weather input for physical-model and station-temperature analyses. Open-Meteo remains a documented comparison layer.

**Files:** [resolve_jma_daily_stations.py](../scripts/resolve_jma_daily_stations.py), [fetch_jma_daily_streaming.py](../scripts/fetch_jma_daily_streaming.py), [build_jma_weather_table.py](../scripts/build_jma_weather_table.py), [jma_daily_observed_streaming.csv](../data/jma_daily_observed_streaming.csv), [jma_observed_temperatures.csv](../data/jma_observed_temperatures.csv), [station_year_weather_jma.csv](../data/station_year_weather_jma.csv), [jma_weather_validation.txt](../data/jma_weather_validation.txt).

### H21: Official JMA temperatures preserve the regional duration pattern

**Test:** Rerun station temperature regressions using `station_year_weather_jma.csv` rather than Open-Meteo data.

**Result:** JMA duration slopes remain positive in Kyoto (**+1.18**), Fukuoka (**+1.37**) and Kagoshima (**+1.10** days/$^\circ$C), and negative in Aomori (**−0.21**), Akita (**−0.10**) and Wakkanai (**−0.28**). Temperature-bloom slopes remain negative at nearly every station.

**Decision:** **Supported as a regional association, with source-corrected coefficients.**

**Files:** [station_physical_analysis.py](../archive/scripts/station_physical_analysis.py), [station_temperature_sensitivity_jma.csv](../data/station_temperature_sensitivity_jma.csv), [station_year_weather_jma.csv](../data/station_year_weather_jma.csv).

### H22: The fixed 400-degree model is accurate with official JMA daily temperatures

**Test:** Use JMA daily Kyoto observations, base temperature $0^\circ$C, February 1 start, 400 degree-day threshold, and train years $\leq 1990$ versus test years $>1990$.

**Result:** The degree-day model has in-sample RMSE **9.3941 days** and out-of-sample RMSE **7.2938 days**. The matched linear model has **2.3138** and **4.0473 days**, respectively, using 37 paired Kyoto years.

**Decision:** **Rejected as an accurate fixed model.** It remains a transparent mechanistic baseline, not a final physical equation.

**Files:** [jma_degree_day_model.py](../archive/scripts/jma_degree_day_model.py), [kyoto_jma_degree_day_results.csv](../archive/data/kyoto_jma_degree_day_results.csv).

### H23: The moving-equilibrium model is superior with official JMA temperatures

**Test:** Rerun the moving-equilibrium model and its same-split station-specific temperature baseline with JMA weather.

**Result:** Moving-equilibrium median test RMSE is **4.3176 days**, baseline median is **4.0455 days**, and the moving model improves at 9 of 19 stations. All relaxation confidence intervals include zero.

**Decision:** **Rejected as a final superior model.** Retain as exploratory dynamics framing only.

**Files:** [station_moving_equilibrium.py](../archive/scripts/station_moving_equilibrium.py), [station_moving_equilibrium_jma.csv](../archive/data/station_moving_equilibrium_jma.csv), [station_moving_equilibrium_jma.png](../archive/plots/station_moving_equilibrium_jma.png).

### H24: The two latitude coefficients are duplicate calculations

**Test:** Compare the 73-station regression of duration trend against latitude with the separate 20-station regression of duration-temperature slope against latitude.

**Result:** They use different inputs and are not duplicates. The 73-station duration-trend regression is **−0.1037**, $R^2 = 0.3947$. The 20-station duration-temperature-slope regression is **−0.1175**, 95% CI **[−0.1527, −0.0823]**, $R^2 = 0.7318$.

**Decision:** **Resolved.** Both are exploratory regional associations, but they should be reported as separate analyses with separate tables.

**Files:** [station_duration_slope_latitude_jma.csv](../data/station_duration_slope_latitude_jma.csv), [station_duration_temperature_slope_latitude_jma.csv](../archive/data/station_duration_temperature_slope_latitude_jma.csv), [station_physical_analysis.py](../archive/scripts/station_physical_analysis.py).

### H25: The fixed degree-day RMSE ordering indicates a code bug

**Test:** Recompute the saved JMA degree-day RMSE values directly from [kyoto_jma_degree_day_results.csv](../archive/data/kyoto_jma_degree_day_results.csv), separating fixed degree-day predictions from the linear model fitted only on training years.

**Result:** The reported values reproduce exactly: fixed degree-day RMSE **9.3941** train and **7.2938** test; linear RMSE **2.3138** train and **4.0473** test. The degree-day prediction is fixed and not fitted on the training data, so its test error being lower than its train error is possible by chance and is not, by itself, a bug.

**Decision:** **Resolved, but the model remains weak.** The fixed 400-degree model is not adopted as the final equation because its JMA test error is worse than the linear model.

**Files:** [jma_degree_day_model.py](../archive/scripts/jma_degree_day_model.py), [kyoto_jma_degree_day_results.csv](../archive/data/kyoto_jma_degree_day_results.csv).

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

**Files:** [phase_space_smoothing_sensitivity.py](../scripts/phase_space_smoothing_sensitivity.py), [phase_space_smoothing_sensitivity.csv](../archive/data/phase_space_smoothing_sensitivity.csv), [station audit](../data/advanced_dynamics_station_audit.csv), [sensitivity plots](../plots/phase_space_smoothing_sensitivity/).

### H28: Detrended annual bloom dates contain candidate periodic peaks, not validated cycles

**Test:** For the same four representative stations, scan sinusoidal fits over periods of 3–30 years in residuals from linear, quadratic and smoothing-spline (`s/n=25`) trend fits. Use actual observation years, retain missing-year gaps, and compare peak periods and the fraction of residual variance explained across detrending methods. The scan is descriptive; it does not calculate a significance level or validate forecasts.

**Result:** Most station/stage peak periods are similar across the three detrending choices, but the strongest candidate explains only about 10–18% of the detrended variance. Wakkanai first bloom is especially trend-sensitive: the linear detrend's largest peak is at the 30-year search boundary, while quadratic and spline detrending peak near 6.7 years. A peak at the boundary is unresolved by this record. The other peaks are exploratory candidates only; no correction for searching many periods or autocorrelation-aware null test has been applied.

**Decision:** **No validated periodic component established.** These results prioritize follow-up recurrence and climate-driver tests, rather than support a limit-cycle claim. Candidate periods should not be reported as estimated biological cycles at this stage.

**Files:** [phase_space_oscillation_screen.py](../scripts/phase_space_oscillation_screen.py), [phase_space_oscillation_screen.csv](../archive/data/phase_space_oscillation_screen.csv), [screen plots](../plots/phase_space_oscillation_screen/).

### H29: Smoothed phase-space paths show repeatable closed cycles

**Test:** For the same four stations, measure start-to-end distance relative to total path length, closest phase-state returns separated by at least eight years, and direction agreement at returns. Apply a prespecified 0.10 scaled-distance threshold to raw finite-difference, spline (`s/n=25`) and Gaussian-kernel (`h=7`) paths. Also compare bloom-date anomalies with matched JMA February-March temperature anomalies after removing linear trends.

**Result:** The median endpoint-distance/path-length ratio is **0.418** for spline paths and **0.328** for Gaussian paths; smaller values indicate closer endpoint return. The smoother paths therefore do not consistently close. Some individual smooth paths have close, similarly directed returns, but these occur in only a subset of station/stage/method combinations. The raw finite-difference paths produce many close pairs, but are jagged and yield overlapping pair counts that should not be interpreted as independent cycles. In the matched climate comparison, the median linear-detrended bloom-temperature correlation is **−0.538** across the eight station/stage pairs; this is descriptive co-variation, not evidence for a periodic driver response.

**Decision:** **No repeatable closed orbit established.** Endpoint proximity and close state returns vary with representation, while raw derivative paths are noisy. The temperature plane supports the already observed inverse bloom-temperature relationship but does not demonstrate a recurring forced cycle.

**Files:** [phase_space_recurrence_audit.py](../scripts/phase_space_recurrence_audit.py), [phase_space_recurrence_audit.csv](../archive/data/phase_space_recurrence_audit.csv), [recurrence plots](../plots/phase_space_recurrence_audit/).

### H30: Periodic models improve held-out bloom-date predictions

**Test:** Compare temperature-only, trend-only, trend-plus-temperature, training-selected trend/temperature/periodic, and one-step AR(1)-plus-trend-plus-temperature models. Use the same JMA-matched consecutive-year observations for each model, train through 1990 and test after 1990. Select each periodic model's period from training data only. The AR model uses the previous observed bloom date and is therefore a one-step forecast, not a recursive long-range forecast.

**Result:** Across eight station/stage pairs, median test RMSE was **4.195 days** for temperature only, **6.098** for trend only, **4.502** for trend plus temperature, **4.823** for trend, temperature and a selected period, and **4.446** for one-step AR plus trend and temperature. The periodic model beat temperature only at **1 of 8** pairs. AR beat temperature only at 4 of 8 pairs, but had higher median error. Each test set had 34 years; training samples ranged from 26 to 37 years because the comparison requires consecutive matched observations.

**Decision:** **No held-out evidence that a periodic bloom component improves prediction.** Temperature-only remains the strongest median baseline in this small representative set. The result is exploratory, with four stations and one temporal split; the periodic search is not evidence for an autonomous limit cycle.

**Files:** [validate_recurrence_models.py](../scripts/validate_recurrence_models.py), [holdout scores](../archive/data/recurrence_model_holdout_scores.csv), [test predictions](../archive/data/recurrence_model_holdout_predictions.csv), [prediction plots](../plots/recurrence_model_holdout/).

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

**Files:** [candidate script](../scripts/jma_chill_forcing_candidates.py), [candidate scores](../data/jma_chill_forcing_candidates.csv), [predictions](../archive/data/jma_chill_forcing_candidate_predictions.csv), [plot](../plots/jma_chill_forcing_candidates.png), [seasonal JMA extension](../data/jma_daily_seasonal_extension.csv).

### H34: Thermal-threshold models transfer poorly across stations

**Test:** Compare first-bloom models in three expanding chronological holdouts (training through 1980, 1990, and 2005; 23 station-window comparisons) and leave-one-station-out validation across eight stations. Thresholds are selected on training data only. The pooled station holdouts include temperature-only and temperature-plus-latitude baselines.

**Result:** Median chronological RMSE was 3.59 days for station-specific February--March temperature, 2.48 for forcing only, and 2.48 for sequential chill plus forcing. Forcing beat the temperature baseline in 17/23 windows; the sequential model did so in 16/23. Sequential chilling beat forcing in 5 windows, lost in 5, and tied in 13. In leave-one-station-out tests, median RMSE was 7.28 days for pooled temperature, 7.14 for pooled temperature plus latitude, and 9.08 for both forcing-only and sequential chilling plus forcing.

**Decision:** The chronological comparison suggests a possible within-station benefit from a tuned thermal threshold, but the cross-station result does not generalize. The chill proxy adds no consistent value. Keep the station-specific temperature regression as the reliable baseline and treat the physical candidates as exploratory.

**Files:** [validation script](../scripts/validate_chill_forcing_models.py), [scores](../data/jma_chill_forcing_validation_scores.csv), [predictions](../archive/data/jma_chill_forcing_validation_predictions.csv), [plot](../plots/jma_chill_forcing_validation.png).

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

**Files:** [validation script](../scripts/validate_temp_distribution_models.py), [scores](../data/temp_dist_model_scores.csv), [predictions](../archive/data/temp_dist_model_predictions.csv), [paired bootstrap summary](../data/temp_dist_model_summary.csv).

### H37: Broad chill/forcing grid is exploratory and does not validate a chilling benefit

**Test:** Sweep 168 fixed configurations combining degree-day or Q10 forcing with calendar starts, a simple chill-day proxy, or a Utah chill-unit proxy. Use the 20-station November--May JMA data (1,378 station-seasons) and chronological plus leave-one-station-out evaluation. Curves are cached, and test years with no threshold passage are scored at June 1 rather than omitted.

**Result:** Choosing the best configuration from the same reported holdouts gives LOSO median station RMSE of 4.85/3.94 days for first/full bloom for chill-day candidates, versus best force-only values of 5.12/5.05. But this compares the post-hoc winners from 168 settings, with no nested selection, so the apparent improvement is optimistically biased. Chronological top scores are especially misleading: the raw best is 2.05/2.21 days on only 6 stations; among configurations with at least 15 stations, the lowest medians are 4.34/3.71 days on 17 stations. These are not a prespecified confirmatory comparison. The simple chill-days rule also accumulates more chill the colder it gets and is not a validated species-specific model.

**Decision:** Retain the earlier leakage-controlled result (H34) as the interpretable evidence: the simple chilling term did not improve transfer over forcing-only, and both performed worse than the temperature-plus-latitude baseline in LOSO. Do not infer a chilling benefit from the grid winners. A defensible follow-up would select model settings entirely within training data and compare only a small prespecified set against the linear baseline on an untouched temporal period.

**Files:** [grid script](../archive/scripts/fit_chill_force_grid.py), [scores](../data/chill_force_grid_scores.csv), [predictions](../archive/data/chill_force_grid_predictions.csv).

### H38: Training-only selection of JMA temperature-distribution features gives small, mixed gains

**Test:** Use four JMA-derived pre-bloom distribution features in a rolling-origin, nested selection. For each stage and outer fold, select the best candidate (baseline, one feature, or the four-feature group) using only an earlier inner period, refit on all outer-training years, and score on three non-overlapping test periods: 1981--1990, 1991--2005, and 2006--2024. Baseline and selected model use the same complete-case station-years within each fold.

**Result:** The selected model improved median station RMSE in all three first-bloom periods: 3.51 to 3.36, 3.24 to 3.14, and 4.14 to 3.92 days. For full bloom it selected a warm-spell feature in the first period (3.56 to 3.67), the baseline in the second (3.52 unchanged), and a warm-spell feature in the last (4.13 to 4.07). Paired station-bootstrap intervals for the median station-RMSE difference span zero in most comparisons. The chosen feature changes by period, and the gains are small.

**Decision:** JMA mean-temperature distribution summaries may add modest predictive information, but this is not a stable physical response law and does not establish a strong improvement. These folds reduce leakage from feature selection; the candidate pool was still motivated by an earlier full-record exploratory screen. See the scores, per-fold predictions, and summary files.

**Files:** [nested validation script](../scripts/validate_temp_distribution_nested.py), [scores](../data/temp_dist_nested_scores.csv), [predictions](../archive/data/temp_dist_nested_predictions.csv), [summary](../data/temp_dist_nested_summary.csv).

### H39: Open-Meteo maximum temperature is a repeated nested predictor; other environmental features are inconclusive

**Test:** On the common 18-station multivariable-weather subset (1,198 station-years), extend the same nested rolling-origin design to 15 features: JMA mean-temperature summaries; Open-Meteo minimum/maximum temperature, DTR, and frost counts; humidity, pressure, sunshine; and pre-bloom precipitation total/wet-day count. Candidate selection is inside the earlier training window. All candidate and baseline predictions use the same complete-case station-years. Precipitation summaries use the same 31-day climatological pre-bloom window; wet days are defined as at least 1 mm.

**Result:** Open-Meteo maximum temperature was selected in four of six stage/fold comparisons and minimum temperature in one. For first bloom, median station RMSE changed from 3.51 to 3.13 days (1981--1990), 3.17 to 3.16 (1991--2005, precipitation selected), and 3.94 to 3.03 (2006--2024). For full bloom it changed from 3.56 to 3.44 (minimum temperature), 3.31 to 2.62, and 3.99 to 3.33 (maximum temperature). Paired station-bootstrap intervals were broad; only the last first-bloom and last full-bloom comparisons clearly excluded zero. Humidity, pressure, and sunshine were not selected; precipitation was selected once but provided virtually no outer-fold gain.

**Limitations and decision:** This is promising evidence that the daily temperature distribution, especially its maximum, may carry information beyond the JMA February--March mean. It remains exploratory: the candidate pool was informed by prior full-record screening; there are only 16--18 test stations; and Open-Meteo daily max/min have not been validated against JMA station observations. The project’s official daily file currently stores JMA daily mean temperature only. JMA’s archive offers daily maximum and minimum temperature observations, but retrieving the historical station-month series requires a separate substantial request. Validate the grid Tmax/Tmin against JMA before making a biological claim. No direct JMA comparison exists for the Open-Meteo humidity/pressure/sunshine variables in the current files.

**Files:** [nested environmental validation script](../scripts/validate_env_distribution_nested.py), [scores](../data/env_dist_nested_scores.csv), [predictions](../archive/data/env_dist_nested_predictions.csv), [summary](../data/env_dist_nested_summary.csv), [weather-source validation summary](../data/weather_source_daily_validation_summary.csv).

### H40: File audit narrows the proposed JMA max/min fetch

**Audit:** At the time of this 2026-10-23 audit, the workspace contained 85 Python scripts and 117 CSV files. Most CSVs are derived scores, predictions, bootstrap samples, or intermediate tables rather than independent source data. The historical audit is preserved in `../archive/docs/project_file_audit.md`; current inventories are `docs/data_inventory.md` and `docs/plot_lineage.md`.

**Correction to earlier data notes:** The current Open-Meteo multivariable file has 20 sites, while only 18 have complete pre-bloom Tmax/Tmin features and enter the nested environmental screen. The JMA max/min output is already partially populated. Its manifest grew during this audit; at the latest read it contained 620 completed keys (Wakkanai 504, Asahikawa 116), so a fetch appears to be in progress. The default fetch script would request 10,080 station-month pages (20 sites × 72 years × 7 months), not the previously stated 9,072. I did not start or stop the fetch.

**Decision:** A JMA comparison limited to the 31-day pre-bloom feature windows is estimated at 2,432 station-month pages for 1954--2024 or 1,165 for 1991--2024 across the 18 feature-covered sites. The live manifest is changing, so a remaining-request count is not stable. The current script does not support the targeted schedule. Do not start another fetch; decide the validation period and narrow the request logic before any future run. See `docs/data_inventory.md` and `docs/research_roadmap.md` for the corrected scope.

### H41: JMA extrema show Open-Meteo offsets; observed Tmax improves later nested folds

**Data and coverage:** The resumed JMA download completed 10,078 of 10,080 requested station-months across 20 stations. The two remaining failures are Matsue March 1953 and December 1954; neither intersects the 1954--2024 pre-bloom windows. The initially relevant failure, Matsue April 1954, was retried successfully. The direct comparison uses 1,278 station-years across all 18 sites with complete pre-bloom features.

**Source agreement:** Bias is JMA minus Open-Meteo. In the 31-day pre-bloom windows, Tmax had +1.78 C mean bias, 2.13 C MAE, 2.61 C RMSE, and daily correlation 0.906 (39,584 paired days). Tmin had +0.62 C bias, 1.64 C MAE, 2.13 C RMSE, and correlation 0.852 (39,599 days). Across station-years, the JMA/Open-Meteo pre-bloom feature correlations were 0.885 for Tmax and 0.827 for Tmin. Frost-day counts (Tmin <0 C) differed by -1.39 days on average (JMA minus Open-Meteo), with 3.20-day MAE and 4.46-day RMSE. Biases vary by station: median station Tmax bias was +1.55 C (range +0.60 to +3.69 C); median Tmin bias was +0.82 C (range -2.55 to +2.03 C). Open-Meteo extrema are therefore not interchangeable with JMA observations without calibration.

**Nested prediction:** Add four JMA features (pre-bloom mean Tmax, mean Tmin, DTR, and frost days) and their four Open-Meteo counterparts to the same chronological inner-selection protocol, using a common 18-station, 1,198 station-year panel. JMA Tmax was selected in all four later-period stage/fold comparisons. First-bloom median station RMSE fell from 3.17 to 2.32 days in 1991--2005 (paired station-bootstrap difference -0.46 days, 95% interval [-1.43, -0.14]) and from 3.94 to 2.76 in 2006--2024 (-0.64, [-1.33, -0.23]). Full-bloom RMSE fell from 3.31 to 2.60 in 1991--2005 (-0.57, [-1.76, -0.15]) and from 3.99 to 3.24 in 2006--2024 (-1.27, [-1.65, -0.73]). The early 1981--1990 folds selected Open-Meteo Tmax/Tmin and did not show a clear improvement. These are predictive results for the 18-station panel; they do not establish a causal effect of Tmax.

**Decision:** The direct comparison confirms material station-dependent offsets in Open-Meteo extrema. The nested test supports JMA-observed pre-bloom Tmax as a useful candidate for later-period bloom-date prediction, while the earlier fold does not replicate the gain. Treat this as a promising, period-dependent predictive result. Do not fetch additional extrema for this analysis; move the avenue to synthesis and literature review.

**Files:** [source-validation script](../scripts/validate_jma_extremes_vs_openmeteo.py), [source-validation summary](../data/jma_extremes_validation_summary.csv), [station details](../data/jma_extremes_prebloom_validation_by_station.csv), [station-year pairs](../data/jma_extremes_prebloom_feature_validation.csv), [nested model script](../scripts/validate_jma_extremes_nested.py), [nested scores](../data/jma_extremes_nested_scores.csv), [predictions](../archive/data/jma_extremes_nested_predictions.csv), [summary](../data/jma_extremes_nested_summary.csv).

### H42: Professor's tipping paper read; distinguish its phase fitting from the existing Kyoto transition fit

**Paper read:** *Predicting climatic tipping points* (Chaos 33, 021101, 2023; supplied PDF `jb_etal_chaos_tippingpts.pdf`). Its model is a generalized logistic ODE for fossil-fuel CO2, with time-varying growth rate, carrying capacity, and source/sink term. The authors first smooth the CO2 record, estimate its derivative, and inspect derivative-versus-state curves. They partition the record into growth phases so each phase contains one quadratic peak, fit the logistic parameters within each phase, and combine the phase-specific parameters as step functions. A logistic state variable, equivalently written as a tanh ramp, smooths simultaneous parameter changes at a transition. The paper then analyzes equilibria/manifolds and a rate threshold in that specified dynamical system. Its extrapolation additionally projects parameter trends and adjusts curve parameters for continuity.

**Interpretation:** The user's “multiple smaller curves” description is partly right: the paper fits several phase-specific growth curves/parameter sets. Its main construction is not an arbitrary collection of unrelated local trend curves; the phases share a particular ODE structure and transitions are represented by a common smooth parameter ramp. The tipping conclusion depends on that ODE's equilibria, basins, and saddle-manifold connection, not simply on finding a bend or a better piecewise fit.

**Existing project work:** `scripts/kyoto_transition_models.py` already compares a linear trend, a segmented linear trend, and a smooth logistic transition for Kyoto bloom DOY, a long March-temperature reconstruction, and observed March temperature. It uses the same logistic/tanh transition family, but fits each series separately. For Kyoto bloom, the full-record smooth fit estimates a broad transition (midpoint about 1966, 10–90% duration about 137 years); the segmented optimum is at the lower allowed edge (1885). Those are descriptive in-sample fits, not evidence for a biological tipping point. The current run did not model a time-varying bloom-temperature coefficient. The temperature reconstruction is not independent of bloom; treat its parallel transition as a comparison, not external validation. A direct merge of instrumental March temperature and bloom gives 118 overlapping years (1881--2005), a feasible pilot sample for the next association test.

**Decision / next test:** Do not transplant the CO2 logistic equation or its rate-induced-tipping claim to annual bloom dates. Continue the paper-inspired work as a modest regime-change test: compare a constant temperature-response slope with a single smooth time-varying slope in a Kyoto bloom-on-temperature model, alongside a no-temperature trend baseline. Select/estimate the transition within training data, score chronologically held-out years, and report block-aware uncertainty and sensitivity to the temperature window. Check the observed-temperature overlap and sample size first. Interpret any result as a changing statistical association, not tipping or causation. Do not create another script until the existing transition code/data are checked for reuse; ask the user before any new script as requested.

**Gemini-plan data gate:** The supplied plan (now preserved at `../archive/docs/Cherry Phenology Research Plan.md`) proposed reconstructing hourly temperatures and calculating chill portions. Its statement that Open-Meteo Tmax is +1.78 °C relative to JMA reverses the comparison: H41 defines bias as JMA minus Open-Meteo, which is +1.78 °C (and +0.62 °C for Tmin). The plan's “gapless synthetic hourly” framing overstates what modeled weather establishes; the Dynamic Model's hourly sensitivity and cultivar thresholds cannot be assumed valid from annual bloom dates alone. H44 later completed a three-season observed-hourly feasibility comparison; see the current H44 entry rather than treating this historical gate as current status.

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


## Week 1 editorial audit — 2026-11-04 (existing outputs)

The saved Aono/JMA overlap table contains 58 shared nonmissing years (1953–2010), with 13 exact normalized-DOY matches. These records overlap and are not independent confirmations. The saved nested JMA window table contains 47 outer test years (1978–2024), selected March in every fold, and gives RMSE 2.524 days for March versus 3.002 for February–March. Reproduction of the adopted Kyoto JMA model from the existing 72-row joined table gives intercept 119.5477, slope −2.8777 days/°C (95% CI [−3.3051, −2.4503]), and R² 0.7204.

JMA's biological-seasonal observation guideline specifies Somei-yoshino as the standard cherry target, with substitute species in regions where it does not grow. This does not resolve every historical “Not stated” record; the Yoshino-group label remains an assumption. See the official [JMA guideline](https://www.data.jma.go.jp/sakura/data/shishin.pdf).

The H34 2.48-day forcing result is an eight-station first-bloom chronological pilot with thresholds selected by training bloom-date error; the later 20-station shared-response comparison has two bloom stages and fits rate curves by accumulated-exposure consistency. Their test populations and training objectives differ, so the scores are not contradictory. The claims ledger and discrepancy audit record the detailed scores and sources. H44 hourly provenance was added to `data_inventory.md`; the H44 interpretation remains the bounded three-season result above. Report writing, previously deferred in H44, is now authorized by `FINAL_REPORT_BRIEF.md`.

## Follow-on study: annual species/status metadata audit — 2026-11-26

**Scope:** This is separate follow-on work after the report freeze. It does not revise report claims or create a new H-number for the submitted report. No analysis script was created.

**Sources and join:** Downloaded the official JMA cherry-flowering and full-bloom cumulative CSVs from the [JMA annual CSV page](https://www.data.jma.go.jp/sakura/data/download_ruinenchi.html): `data/jma_sakura_004.csv` and `data/jma_sakura_005.csv`. They are preserved in JMA's Shift-JIS/CP932 encoding. Matched local English station series to JMA numbered/Japanese stations using the combined first- and full-bloom date fingerprints. The match is one-to-one for 102 sites; all 12,407 nonmissing local stage/year dates exactly match the official values. Yakushima has only two total matched dates (one per stage) and is the low-confidence station crosswalk. The joined 7,446-row audit is `data/station_year_species_audit.csv`.

**Code interpretation:** JMA's [CSV format guide](https://www.data.jma.go.jp/sakura/data/ruinenchi/format_ruinenchi.pdf) defines `rm=6/7` as substitute target on-premises/nearby and `rm=8/9` as regular target on-premises/nearby. Some nearby observations before 1988 may be coded as on-premises. For cherry flowering, JMA says codes 3/4 are not used in statistics. The source panel contains one such dated record: Ishigaki Island, first bloom 1987, `rm=4`; it is retained in the audit as quality-excluded. `rm=0` indicates no annual observation. The annual code does not name the exact species.

**Panel results:** In 1953–2025, first-bloom codes comprise 5,179 regular, 1,068 substitute, 1,198 no-observation, and one quality-excluded record; full-bloom codes comprise 5,148 regular, 1,011 substitute, and 1,287 no-observation records. All 6,115 station-years with both stage codes have the same exact `rm` code for first and full bloom. All 81 stations with no Kaggle species note are regular-target-coded in every observed year, including all observed years for the 73 “Not stated” stations in the 1961–2010 report cohort. Per JMA's general policy, Somei-yoshino is the likely target for this group, but the annual codes do not identify the exact specimen tree.

**Named-note audit:** All observed Taiwan-cherry and Kurile-cherry note station-years are substitute-coded. Nine of ten Sargent-cherry note stations are substitute-coded in every observed year; Iwamizawa is regular-coded through 1980, then substitute-coded from 1981 through its last observed years in 2006. Kutchan's first-bloom status aligns with its source note at the category level: 41 observed years through 1994 are substitute-coded, and all 12 observed years from 1995–2006 are regular-coded. “Yoshino Cherry” remains exact-cultivar ambiguous; no taxon is extrapolated past the note's 2006 endpoint.

**Weather overlap:** The existing JMA weather-matched panel (`data/station_year_weather_jma.csv`) has 1,355 station-years over 20 sites (1953–2024), with 1,137 regular and 218 substitute target records per stage. Sixteen stations are regular-only, three are substitute-only (Wakkanai, Asahikawa, Urakawa), and Iwamizawa transitions. All substitute-coded station-years in this 20-site weather panel have Sargent-cherry notes. Hikan-zakura and Kurile-cherry transfer cannot be estimated from this weather panel without adding sites/weather series.

**Decision and limits:** The “Not stated” series can now be treated as annual JMA regular-target class rather than an unsupported Yoshino-group assumption; exact specimen identity remains unverified. The regular-vs-Ezo/Sargent split is feasible for an initial 20-site transfer pilot, but the substitute group has only four station identities (three substitute-only plus the transitioning Iwamizawa), and the other named taxa lack weather overlap. Next work should source specimen-tree and observation-site histories, beginning with Iwamizawa's 1981 status transition and Kutchan's 1994/1995 change, then decide whether to expand daily weather to the full phenology network before modeling. Leave `report.tex` frozen.

### Follow-on addendum: JMA confirms Kutchan species interval

JMA's historical [flowering table for 1991–2000](https://www.data.jma.go.jp/sakura/data/sakura003_04.html) and [full-bloom table for 1981–1990](https://www.data.jma.go.jp/sakura/data/sakura004_03.html) explicitly state that Kutchan observed Ezo-yamazakura through 1994 and Somei-yoshino from 1995 through 2006. This resolves the cultivar ambiguity in Kaggle's “Yoshino Cherry” wording within that interval. The joined annual codes agree: observed 1994 data are substitute-coded and 1995–2006 data regular-coded. I updated the Kutchan stage-specific `Candidate_Taxon` fields in `data/station_year_species_audit.csv` to reflect the official dated note. No species is assigned after 2006.

### Follow-on addendum: official decade tables resolve annual JMA target taxa — 2026-11-26

Parsed all eight official JMA historical flowering tables covering 1953–2026 (`sakura003_00.html` through `_07.html`). Each page lists the station's alternative species, and JMA states that a blank alternative means Somei-yoshino. A length-prioritized Japanese station-name match validates exactly 102/102 stations on every page; the alternative list is identical across all eight decades: 10 Ezo-yamazakura, 9 Hikan-zakura, 1 Chishima-zakura, and 82 blank/default Somei-yoshino entries (Kutchan is separately footnoted). The official tables include the explicit Kutchan note: Ezo-yamazakura through 1994, Somei-yoshino 1995–2006.

Updated `data/station_year_species_audit.csv` with `JMA_Decadal_Alternative_Species`, `First_Bloom_Assigned_Target_Taxon`, `Full_Bloom_Assigned_Target_Taxon`, and `Taxon_Assignment_Evidence`. For annual records, `rm=8/9` maps to the regular Somei-yoshino target; `rm=6/7` maps to that station's named alternative. Kutchan's explicit dated exception is applied. No-observation years remain labeled as such; the Ishigaki 1987 code-4 quality-excluded target is retained as Hikan-zakura but remains excluded from statistical use. The target crosswalk resolves annual JMA species labels, not specimen-tree identity, replacement history, or taxonomic confirmation of each observed tree.

This corrects the earlier provisional inference that the decade alternative table still left all substitute-year taxa unresolved. It also sharpens the Iwamizawa history: the Ezo alternative is listed in the decade table, but its annual target was Somei-yoshino while regular-coded through 1980 and Ezo-yamazakura while substitute-coded from 1981. Project status, data inventory, and study plan were updated accordingly; `report.tex` remains untouched and frozen. Sources: [JMA 1953–1960 table](https://www.data.jma.go.jp/sakura/data/sakura003_00.html), [1961–1970](https://www.data.jma.go.jp/sakura/data/sakura003_01.html), [1971–1980](https://www.data.jma.go.jp/sakura/data/sakura003_02.html), [1981–1990](https://www.data.jma.go.jp/sakura/data/sakura003_03.html), [1991–2000](https://www.data.jma.go.jp/sakura/data/sakura003_04.html), [2001–2010](https://www.data.jma.go.jp/sakura/data/sakura003_05.html), [2011–2020](https://www.data.jma.go.jp/sakura/data/sakura003_06.html), [2021–2026](https://www.data.jma.go.jp/sakura/data/sakura003_07.html).

**Next:** audit observation-site and specimen-tree continuity for the 20 weather-matched stations, prioritizing Iwamizawa and Kutchan; then freeze the defensible transfer cohort before any model fitting.

### H45: Priority report section documents how Sunny, Balakrishnan, and Kurths informed the project — 2026-12-01

**User direction:** The user reopened the sole report and asked that the professor's paper be treated as an explicit priority, with a clear account of how it informed the work. They also supplied the teammate's `nld_dynamics_summary.pdf` and asked us to take it into account. No large data import or new analysis script was requested or needed.

**Report change:** Added a standalone section to `docs/report.tex` with the full Sunny, Balakrishnan, and Kurths (2023) citation and DOI. It describes the paper's generalized-logistic CO2 state and logistic parameter ramp, its rate-induced and basin/transition threshold conditions, and explicitly distinguishes that system from the annual bloom-date analyses. It records the teammate's phasewise tanh-to-NLD parameter mapping and two-equilibrium limitation, then connects the paper to the already completed moving-equilibrium analysis (H23) and Kyoto varying-slope transition test (H43), with their bounded results. The report also says the teammate summary's 49 gradual / 52 optimizer-bound station curve groups are exploratory and not evidence of tipping.

**Interpretation and caveat:** The paper informed model framing and motivated tests; it did not supply direct evidence that cherry flowering has tipped. The phasewise tanh parameter mapping is a derivation reported in the companion summary. The underlying `nld_dynamics_insights.py` named by that summary is not in the repository, so the 49/52 station classifications are attributed to the companion team analysis and marked as requiring reproduction before stronger claims. H23 and H43 already have project result files and detailed research-log entries.

**Documentation:** Updated `PROJECT_STATUS.md`, `FINAL_REPORT_PLAN.md`, `reference_paper_notes.md`, and appended claims CL29–CL33 to the report claims ledger. `report.tex` remains the sole report. Overleaf compilation and layout are user-managed and have not been run here. Next: user reviews the new section in Overleaf; separately recover/reproduce the teammate NLD analysis implementation before expanding its numerical conclusions. Continue the species-aware station-history work after this priority synthesis.

**H45 clarification (2026-12-01):** The report does not present the teammate summary's 49/52 station-count classifications as numerical findings, because the named fitting script and its outputs are not archived in the repository. The report now includes only the summary's qualitative optimizer-bound caveat, explicitly attributes it to the teammate's companion analysis, and states that station-count claims await code/output recovery and audit. The 49/52 figures remain logged as a reproduction target, not a report claim.

**H45 document-scope note (2026-12-01):** A read-only folder audit also found `docs/dynamical_analysis_report_v2.tex`, an older coauthored draft by Sanchit Dogra and Siddharth. It was not edited or moved; `docs/report.tex` remains the user's sole authoritative report. This note prevents confusion when opening the project folder.

### H46: Phasewise logistic solution does not improve later-year station predictions — 2026-12-01

**Question and paper connection:** Sunny, Balakrishnan, and Kurths (2023) use a generalized logistic state equation with time-varying parameters and a smooth logistic ramp. During a phase with fixed parameters, the state trajectory has a tanh form. I independently tested that phasewise solution against the modern JMA station bloom series. This is equation-level use of the paper; it is not a fit of its full coupled CO2/parameter-ramp model and does not estimate a rate-induced tipping threshold.

**Cohort and fit:** Joined `station_year_phenology.csv` to the annual target taxa in `station_year_species_audit.csv` and retained observed Somei-yoshino target years. Per station/stage, trained on years through 1990 and evaluated in 1991 onward, requiring at least 25 training and 10 test observations; 74 stations qualified for each stage. The NLD phasewise solution was (D=c_0+c\tanh[a((t-1990)/10-T)]). It was fitted with 18 train-only multistart least-squares initializations and bounds (c_0\in[0,220]) DOY, (c\in[-100,100]) days, (a\in[0.005,8]) per decade, and (T\in[-15,8]) decades relative to 1990. The baseline was a station-specific OLS linear trend on the same training records. No external data were imported and no script was created.

**Results:** First bloom used 2,108 test station-years; median station RMSE was 6.31 days for linear versus 10.64 for tanh. The median paired tanh-minus-linear RMSE difference was +4.33 days (10,000-resample station-bootstrap 95% interval +3.69 to +5.53); tanh won at 11/74 stations. Full bloom used 2,125 test station-years; median RMSE was 5.53 versus 10.82 days, paired median difference +4.83 days (bootstrap interval +3.97 to +5.77), and tanh won at 9/74 stations. The station bootstrap ignores spatial dependence and is descriptive. The fitted steepness hit its imposed upper bound at 70/74 first-bloom and 68/74 full-bloom sites, indicating that these transition-rate estimates are not identified under this fit.

**Bound sensitivity and interpretation:** A coarse refit with upper steepness caps of 1 and 2 per decade led to much larger and substantially different held-out errors than the cap-8 fits. This confirms that fitted future equilibria and errors depend strongly on imposed bounds. The phasewise tanh solution did not produce a reliable predictive gain; apparent plateaus are consequences of the chosen functional form, not measured biological equilibria. No tipping, bifurcation, or causal climate transition is established.

**Outputs and report:** Saved station/stage scores and fitted parameters to `data/paper_nld_tanh_holdout_scores.csv`, stage summaries to `data/paper_nld_tanh_holdout_summary.csv`, and cap sensitivity summaries to `data/paper_nld_tanh_cap_sensitivity.csv`. Added a new section based only on this original analysis to `docs/report.tex`; it contains no mention of teammate work. The previously added section summarizing the teammate's analysis was removed. Updated data inventory, project status, report plan, standing brief, and claims ledger. Overleaf compilation/layout remains user-managed and was not run here.

### H47: Initial specimen-tree and observation-history audit — 2026-12-01

**Question:** Do the known Iwamizawa and Kutchan target-species transitions also establish sample-tree replacement, station relocation, or another break in the observation process?

**Method:** Reviewed JMA's biological-seasonal guidance and public historical flowering records, the Sapporo regional biological-season page, and available Kutchan town publications. JMA guidance says standard-tree replacements should be documented with the change date/reason, old and new tree locations, comparison observations, and photos; tree transplants are reported regardless of distance. This specifies the metadata one should seek, but does not establish station-specific history. The regional page provides past bloom dates but no tree-change history for either site.

**Findings:** (1) Iwamizawa's annual codes and official alternative-species table show a target switch from Somei-yoshino to Ezo-yamazakura in 1981. The reviewed public material does not establish the individual sample-tree identity, a replacement date, or a site move. Treat it as a species-transition case; do not treat `rm` changes alone as evidence of a move. (2) Kutchan's target interval is Ezo-yamazakura through 1994 and Somei-yoshino from 1995 through the JMA record's 2006 endpoint. A Kutchan town publication says municipal staff continued observing the old station's Somei-yoshino sample tree after the observatory closed in 2006. This supports continuity of a named local sample tree after closure, but does not establish exact coordinates, keeper logs, or its individual-tree continuity across the 1994/1995 taxon change. Observer/administrative continuity changes after 2006.

**Transfer-cohort diagnostic:** Joined the annual taxon audit to `station_year_weather_jma.csv`. For each stage, the current panel contains 1,137 Somei-yoshino station-years across 17 stations and 218 Ezo-yamazakura/Sargent station-years across four stations. The Ezo-target sites span 42.16°–45.42°N (median 43.76°N); Somei-target years span 31.56°–43.21°N (median 34.98°N). Three Ezo stations are Ezo-only; Iwamizawa contributes 26 years per target taxon across the 1980/1981 transition, so the taxa have no contemporaneous within-site overlap. Hikan-zakura and Kurile-cherry groups are absent from this 20-station weather match. Saved the stage-specific counts, station lists, and latitude summaries in `data/species_transfer_overlap_summary.csv`.

**Decision:** Saved a two-site evidence matrix to `data/station_history_audit.csv`. Kutchan is outside the weather-matched cohort. The current 20-station data support a descriptive regular-target versus Ezo-target transfer challenge, but do **not** identify an independent species effect: taxon is nearly separated by latitude/site, with no contemporaneous within-station taxon overlap. Any initial analysis must frame species as a transfer stratum, not a causal species coefficient. Before fitting, audit the other 18 station histories and assess whether adding species-diverse stations/weather can produce geographic overlap. Do not use Kuroshio/SST as the next step until this cohort is frozen.

**Sources:** [JMA biological seasonal observation guidance (sample-tree changes and relocations)](https://www.data.jma.go.jp/sakura/shishin.pdf#page=6); [JMA Sapporo regional biological-season page](https://www.data.jma.go.jp/sapporo/tenki/kansoku/seibutukisetu/life.html); [JMA 1981–1990 flowering table](https://www.data.jma.go.jp/sakura/data/sakura003_03.html); [Kutchan town 2015 publication](https://www.town.kutchan.hokkaido.jp/file/contents/1969/16940/2015_06_Part2.pdf#page=1); [Kutchan town 2020 publication](https://www.town.kutchan.hokkaido.jp/file/contents/3634/40274/2020_06.pdf#page=2). The local-government PDFs support only the post-closure observation statement; they do not prove continuity through 1995.

**Next:** Complete the audit across the remaining weather stations, distinguishing (a) explicit documented changes, (b) source searched with no station-specific history found, and (c) not yet audited. Then quantify taxon-by-station/year overlap and decide whether the existing 20-station design supports any interpretable transfer comparison. No report edit, large data import, or new script was made.

### H48: Separate JMA weather-station moves from sample-tree history — 2026-12-01

**Question:** Can historical weather-site changes in the 20-station input be checked independently of cherry sample-tree changes?

**Sources reviewed:** JMA's official observation-overview page says it publishes a station-location history file (coordinates and instrument metadata) and a separate statistical-discontinuity file for relocations. Focused regional JMA histories were found for Osaka, Fukuoka, Kochi, and Nagano. The machine-readable files could not be fetched from this environment (DNS resolution unavailable), so a complete station-ID join is pending; the source URLs and file requirement are documented below.

**Findings:** The Osaka regional history records observation-site moves on 1968-08-01 and 1993-02-01, both inside the phenology panel period, and its station-history PDF lists coordinates. Kochi's official history records a move to the current government building in March 1977, also inside the panel period. Fukuoka moved in 1931 before the study period and records a 1968 building move within the premises. Nagano's station moved in 1917, before the study period; its new building opened in 1953 at the current site. These are meteorological station/office histories; they do not establish where a cherry sample tree was located. The exact match between each narrative office and the JMA weather block used in the panel should be checked against the machine-readable history file.

**Audit-matrix change:** `data/station_history_audit.csv` now lists all 20 weather-matched stations plus Kutchan. It has separate columns for sample-tree/site evidence and weather-station location history. Focused review remains partial: the other station rows are explicitly marked pending, not “no change.”

**Decision:** Potential weather-site discontinuities at Osaka and Kochi should be checked against the exact station block and daily-temperature series before station-year eligibility is frozen. Do not censor years solely from a narrative office move; use JMA metadata/official discontinuity flags and evaluate only confirmed changes. Taxon transfer remains descriptive due to geographic separation; this weather-history check will improve exposure comparability, not solve species confounding.

**Sources:** [JMA station history and discontinuity file index](https://www.data.jma.go.jp/stats/data/mdrr/man/kansoku_gaiyou.html); [Osaka office movement chronology](https://www.data.jma.go.jp/osaka/an-nai/history/cont/01_kansho.pdf); [Osaka surface-observation history](https://www.data.jma.go.jp/osaka/an-nai/history/cont/03_kansoku.pdf); [Kochi history](https://www.data.jma.go.jp/kochi/enkaku.html); [Fukuoka history](https://www.data.jma.go.jp/fukuoka/somu/history.html); [Nagano history](https://www.data.jma.go.jp/nagano/shosai/rekishi_nagano/rekishi_nagano.html).

**Next action requiring local network access:** download JMA's station-location history archive and statistical-discontinuity CSV, then join by JMA block/station number and date. JMA's linked endpoints are `https://www.data.jma.go.jp/stats/data/mdrr/chiten/meta/smaster.index.zip` and `https://www.data.jma.go.jp/stats/data/mdrr/chiten/meta/discnt_sfc.csv`. The shell in this environment cannot resolve `www.data.jma.go.jp`; the user can fetch these compact metadata files locally. No report changes, model fits, or bulk weather imports were made.

### H49: Official JMA sources identify three sample-tree/site epochs in the weather panel — 2026-12-01

**Question:** Can current public JMA sources identify sample-tree/site changes in the 20-station panel, beyond station-level species labels?

**Findings:** (1) Asahikawa changed its Ezo-yamazakura target from Kaguraoka Park to a new tree in the government-office compound for 2020. JMA says it had compared the two trees' dates and found small differences. The existing weather-matched panel has 67 years before the change (1953–2019) and only five after (2020–2024). (2) Kobe reports a Somei-yoshino sample-tree change on 2023-02-01, with the official location at Kobe Oji Zoo; the notice does not identify the old specimen or state whether its exact plot changed. Only two weather-matched years (2023–2024) follow. (3) Osaka says its current Somei-yoshino sample tree has been used at Osaka Castle Park Nishinomaru Garden since 1977; the previous sample-tree location and the mechanism of that change remain unspecified. The weather-matched panel has 16 years before 1977 (1957–1976) and 48 from 1977–2024.

**Cohort consequence:** Preserve these as distinct phenology epochs. Do not pool across Asahikawa 2020 or Kobe 2023 without an explicit sensitivity analysis; those post-change samples are too short to estimate new station-level calibration. For Osaka, exclude or separately flag the 1957–1976 segment for same-tree/site analyses until its earlier sample location is resolved. These target-tree events do not establish changes at the paired weather station; independently, Osaka's weather station moved in 1968 and 1993. The updated rows and sources are in `data/station_history_audit.csv`.

**Sources:** [Asahikawa JMA tree-change notice](https://www.data.jma.go.jp/asahikawa/shosai/houdou/houdou_file/houdou200325.pdf); [Kobe JMA tree-change notice](https://www.data.jma.go.jp/kobe-c/press/2023/2023020101/sakura_hyouhonboku.pdf); [Osaka JMA flowering notice](https://www.data.jma.go.jp/osaka/topics/R07/20250327_sakurakaika.pdf).

**Next:** Continue searching the remaining station-specific JMA/municipal histories, prioritizing explicit sample-tree change notices; then join the JMA weather-site metadata when available. Keep “not located in this search” distinct from “no change.”

### H50: Nagano's 2024 sample-tree replacement falls in the final observed season — 2026-12-01

JMA reports that Nagano's aged Somei-yoshino standard tree was replaced on 2024-02-01 by another Somei-yoshino within the same office compound. JMA reports comparison observations found no difference in flowering/full-bloom dates. Since the new tree was in place before bloom season, the 2024 observation is a new sample-tree epoch; the current weather-matched panel has only that one post-change season through 2024. Record the event and use 2024 as a sensitivity exclusion for analyses requiring a stable individual tree. This does not imply a site relocation. Source: [Nagano Local Meteorological Office, 2024 sample-tree change](https://www.data.jma.go.jp/nagano/shosai/shinchaku/document/20240201_sakura.pdf). Added to `data/station_history_audit.csv`.

### H51: JMA station metadata join completes; Osaka 1993 is wind-only — 2026-12-01

**Method:** Parsed JMA's station-location history archive and surface discontinuity CSV, joined the station history to the 20 weather stations by the JMA block/station suffix, and verified each joined Japanese station name against the local station crosswalk. Matched dated category-10 relocation records to station-year bloom observations where available.

**Result:** All 20 station IDs and Japanese names match. The 1953–2024 panel contains 14 category-10 whole-site relocation events across 11 stations. Their JMA per-element codes for mean, maximum, and minimum temperature indicate series connection (2), relocation correction (3), or no temperature event (0). These are JMA statistical-continuity classifications; this audit does not establish whether the downloaded daily series already incorporates the documented correction. Category-11 events are wind-instrument changes and are kept separate from temperature-site relocations.

**Correction to H48/H49:** Osaka's category-10 temperature-site relocation in this panel is 1968-08-01. The 1993-02-01 entry is a category-11 wind-anemometer move (53.0 m to 94.2 m), not a whole weather-site relocation. The earlier H48/H49 wording that treated 1993 as a weather-station move was incorrect. Osaka's sample-tree history since 1977 is a separate phenology-observation issue and is not resolved by the weather metadata.

**Timing and decision:** The event table records each move's relation to the station's first/full bloom in that calendar year; those comparisons are descriptive and do not imply the move affected bloom. Do not automatically delete a move year. Keep weather-site events separate from sample-tree/site epochs and assess sensitivity after checking the daily series and analysis window. The species transfer limitation remains: the existing Ezo/Sargent and Somei cohorts are geographically separated, so this is a transfer challenge rather than an identified causal species effect.

**Files:** `data/jma_weather_station_history_summary.csv`, `data/jma_weather_station_move_events.csv`, and updated `data/station_history_audit.csv`. Source format: [JMA surface-station discontinuity format](https://www.data.jma.go.jp/stats/data/mdrr/man/surface_discon_format.pdf); metadata index: [JMA station history and discontinuity files](https://www.data.jma.go.jp/stats/data/mdrr/man/kansoku_gaiyou.html).

**Next:** Finish reviewing the remaining sample-tree/site audit rows, then freeze a station-year cohort with explicit flags for target-taxon transitions, phenology epochs, and weather discontinuities. Before fitting transfer models, confirm whether JMA's correction flags are reflected in the daily temperature product and preserve a matched linear baseline with both chronological and leave-one-station-out validation.

### H52: Aomori phenology site changed in 2009; Nara's 2017 weather move needs exposure alignment — 2026-12-01

**Sources and findings:** JMA Aomori states that its current Somei-yoshino sample tree on the meteorological office grounds has been observed since 2009; before that, observations used cherry trees in Gappo Park. This establishes a phenology observation-site epoch, but not individual-tree continuity or an exact transition date within 2009. Nara's JMA weather station moved about 2.4 km on 2017-03-09, and JMA's seasonal-observation page notes a building move that day. The local phenology panel contains Nara first/full bloom on 2017-04-03/08. The reviewed sources do not establish whether the sample tree or observation location moved with the weather station.

**Decision:** Flag Aomori 2009 as a phenology-site break and compare pre/post segments separately when stable-site comparability matters. For Nara, retain the recorded 2017 bloom values but flag their weather exposure as uncertain until sample-tree location is checked. Do not treat either event as evidence of a biological change or assume that a weather-site relocation also moved the phenology tree.

**Files:** Updated `data/station_history_audit.csv`. Sources: [JMA Aomori seasonal-observation note](https://www.data.jma.go.jp/aomori/pub-relations/pdf/saijiki/saijiki2022_01a.pdf); [JMA Nara seasonal-observation page](https://www.data.jma.go.jp/nara/kansoku/seibutsu.html); JMA discontinuity data in `data/jma_station_discontinuities.csv`.

**Next:** Continue station-specific history checks for the unresolved rows, prioritizing Wakkanai, Akita, Yamagata, Kyoto, Fukui, and the southern sites. Then produce a cohort table with explicit stable-epoch eligibility and sensitivity flags before model fitting.

### H53: Station-specific JMA March regressions show stage- and city-dependent performance — 2026-12-02

**Question:** Does Kyoto's JMA March-temperature regression provide a general “best model” result across the other weather-matched stations, and what do station-specific $R^2$ values show?

**Method:** Joined the 1,355 rows in `station_year_weather_jma.csv` to the official annual assigned-target taxa in `station_year_species_audit.csv` by station and year; all rows matched. Fit separate OLS models of first- and full-bloom day-of-year on that station-year's JMA March mean temperature. Iwamizawa is split into its Somei-yoshino (1953–1980) and Ezo-yamazakura (1981–2006) target intervals, producing 21 station–taxon strata across 20 stations. Calculated full-record in-sample $R^2$, then evaluated March-only and February–March-mean regressions with the existing three chronological holdout windows (training through 1980, 1990, or 2005). Predictive $R^2$ is computed within each held-out station/fold group against that group's observed mean. The first two test windows overlap during 1991–1994.

**Results:** Full-record March-only in-sample $R^2$ had a median of 0.581 for first bloom (range 0.069–0.779) and 0.503 for full bloom (0.039–0.774). The city-level values are tabulated in `docs/report.tex` and row-level results are in `data/station_march_temperature_model_scores.csv`. These fit statistics vary widely, can reflect shared trends, and do not measure transfer. Across 58 held-out station/fold groups per stage, March-only median RMSE was 3.63 days for first bloom and 3.49 for full bloom, versus 3.52 and 3.82 for February–March mean. Median predictive $R^2$ was 0.427/0.366 for March and 0.491/0.295 for February–March (first/full). March had lower RMSE in 26/58 first-bloom groups and 35/58 full-bloom groups.

**Decision:** The Kyoto March model remains a strong Kyoto-specific result, but must not be described as a universally best model for all cities. The all-station check finds no single March-only winner for both stages: February–March mean has a slightly lower median first-bloom error, while March performs better on median full-bloom error. These are station-calibrated temporal tests, not unseen-city transfer. For cross-city generalization, retain the leave-one-station-out comparison as the relevant validation design. Keep RMSE primary; report in-sample and held-out $R^2$ with their distinct definitions and grouping.

**Files:** `scripts/analyze_station_march_temperature.py`, `data/station_march_temperature_model_scores.csv`, updated `docs/report.tex`.

### H54: Best-supported predictive approach is linear regression, with no universal winner — 2026-12-02

**Question:** Which model should the report identify as best overall across the tested bloom-date prediction tasks?

**Comparison basis:** Use matched held-out RMSE as the primary criterion and the corresponding within-test-group predictive $R^2$ as a secondary metric. Keep task-specific comparisons separate: Kyoto expanding-window prediction; chronological station-level prediction; and leave-one-station-out (LOSO) transfer. These validation designs answer different questions and must not be collapsed into one score.

**Conclusion:** The best-supported model family is simple linear regression using observed temperature. The Kyoto March-only regression is the strongest dedicated single-station result (47 held-out years: RMSE 2.524 days, predictive $R^2=0.693$). In the matched 20-station comparison, the chronological station-specific February--March linear baseline scores 3.41/3.83 days RMSE and 0.554/0.315 median predictive $R^2$ for first/full bloom. The pooled LOSO February--March temperature-plus-latitude linear baseline scores 4.46/4.90 days RMSE and 0.363/0.135 median predictive $R^2$. The calibrated degree-day model is poor in that matched comparison (chronological RMSE 5.99/6.01, predictive $R^2=-0.482/-0.794$; LOSO RMSE 16.33/16.89, predictive $R^2=-8.467/-10.916$).

**Qualification from H53:** When station-specific March-only and February--March-mean fits are compared across three chronological windows, results are stage-dependent. February--March has lower median first-bloom RMSE (3.52 vs 3.63 days; median predictive $R^2$ 0.491 vs 0.427); March has lower median full-bloom RMSE (3.49 vs 3.82; median predictive $R^2$ 0.366 vs 0.295). Thus report linear regression as the strongest model family, identify Kyoto-March and matched linear baselines for their respective tasks, and avoid calling one window/model universally best. The simple station-specific fits do not establish unseen-city transfer; LOSO results are the relevant evidence for that question.

**Files:** `docs/report.tex`, `data/shared_two_threshold_scores.csv`, `data/shared_two_threshold_predictions.csv`, `data/station_march_temperature_model_scores.csv`.

### H55: Smooth phase-specific parameter changes do not improve Kyoto holdout predictions — 2026-12-02

**Question:** Can the professor's phasewise approach in Sunny, Balakrishnan, and Kurths (2023) be operationalized on Kyoto bloom dates by dividing the chronology into phases and allowing parameters to change smoothly between them?

**Model and paper connection:** Fit Kyoto full-bloom day-of-year from observed March temperature and year. The empirical regression analogue allows zero, one, or two logistic ramps. Each ramp changes the intercept, secular trend, and March-temperature slope. This tests the paper's idea of phase-dependent parameters and a smooth logistic transition, but it is not the paper's generalized-logistic CO2 ODE: bloom date is not modeled as a dynamical state, and no equilibria, basin boundaries, or tipping rate is estimated.

**Evaluation:** Paired Kyoto full-bloom and March-temperature observations provide 118 years (1881–2005). At each of four expanding chronological cutoffs (1960, 1970, 1980, 1990), fit the 0/1/2-transition candidates using training years only and score later years. Breakpoint midpoints are constrained to leave at least 15 observations in each phase; transition scales are searched over 2, 5, 10, 20, and 40 years. AICc selects midpoint and scale within each transition-count model. AICc here is an in-training comparison across candidate fits; test periods overlap across cutoffs and are not independent replications.

**Results:** The zero-transition model had the lowest training AICc at every cutoff. Its held-out RMSE / predictive $R^2$ were 2.789 / 0.615 (1960), 2.824 / 0.571 (1970), 2.953 / 0.605 (1980), and 2.147 / 0.593 (1990). One-transition RMSE / predictive $R^2$ were 4.258 / 0.103, 2.929 / 0.538, 2.938 / 0.609, and 4.727 / −0.974. Two-transition values were 3.042 / 0.542, 2.809 / 0.575, 5.082 / −0.170, and 3.017 / 0.196. The multi-transition fits therefore show no consistent predictive gain; in some folds they perform substantially worse.

**Parameter stability and interpretation:** Selected midpoints often fall near 1896 and 1915–1918, but the scales and resulting phase slopes vary, and later folds select different or extremely broad transitions (up to a 176-year 10–90% ramp). The repeated early midpoints are exploratory features of this grid and objective, not evidence of historical tipping events. This result supports retaining the constant-response Kyoto baseline for this task; it does not rule out phase effects in other stations or different biological variables.

**Files:** `scripts/kyoto_piecewise_parameter_phases.py`, `data/kyoto_piecewise_phase_model_scores.csv`, and `data/kyoto_piecewise_phase_model_predictions.csv`. Report unchanged, per instruction to set it aside.

### H56: Teammate's detailed NLD report reviewed; temperature coupling is the useful next bridge — 2026-12-02

**Document reviewed:** Root-level `nld_detailed_report.pdf`, describing first-bloom-only fits at 101 JMA stations. Its approach fits a one-segment tanh curve and a two-segment smooth blend of tanh curves, selects by BIC, and presents fitted year-by-year scores. It also explicitly names a spring-temperature correction as future work. This is useful context for our paper-inspired work: H46 already tested a phasewise tanh curve against a linear trend on later station years; H55 tests smooth changes in the year and temperature coefficients on the long Kyoto series.

**What can be carried forward:** The report gives a clear candidate to test next: whether annual observed spring temperature improves a trend-only sigmoid or phasewise-sigmoid model on held-out years. H55 already answers a narrower Kyoto question with March temperature in the regression and finds no stable benefit from changing its parameters. A useful follow-up should compare temperature-free and temperature-adjusted versions on identical chronological folds, against the established linear temperature baseline, and report RMSE plus predictive $R^2$. Keep first and full bloom separate and use species-resolved station years where the modern network is involved.

**Audit cautions:** The PDF's 6,247 station-year predictions and per-station tables appear to be fitted/evaluated on the same full records; its RMSE/$R^2$ are therefore fit summaries, not held-out predictive performance. Its own results say BIC selects one regime for 98/101 stations (97%), while two-regime $R^2$ gains for selected representative cities are forced-model in-sample comparisons; those gains do not establish predictive benefit. A fitted sigmoid or a change in curvature does not by itself demonstrate multiple stable states, a bifurcation, or rate-induced tipping. The reported clustering of breakpoints is not causal evidence for a climate regime shift. The promised `piecewise_nld_model.ipynb`, `piecewise_nld_parameters.csv`, and `piecewise_predictions_vs_actual.csv` are not present in the workspace, so the reported numbers and phase-space diagnostics cannot currently be reproduced or audited. Do not import the report's numerical claims into our results without those artifacts and an out-of-sample reanalysis.

**Decision:** Use the teammate report to motivate the temperature-coupling comparison only. H46/H55 remain our independent analyses; neither currently supports a tipping claim. No changes made to `docs/report.tex`.

### H57: Temperature coupling helps sigmoid fits, but piecewise sigmoid does not beat the linear benchmark — 2026-12-02

**Question:** Does adding observed annual March-temperature variation improve the trend-only and piecewise sigmoid curves, and do those models beat the existing linear March baseline on held-out years?

**Data and species handling:** Joined `station_year_weather_jma.csv` to annual JMA first/full-bloom target-taxon assignments. The analysis retained 19 of the 20 weather-matched stations and fit each stage and assigned-taxon stratum separately; the Iwamizawa Somei-yoshino (28 observations) and Ezo-yamazakura/Sargent (26 observations) intervals were below the 30-record eligibility threshold. Cutoffs were 1980, 1990, and 2005, with test windows 1981–1994, 1991–2005, and 2006–2024. Across these cutoffs there are 100 station-stage-taxon-fold comparisons. The first two test windows overlap in 1991–1994 and are stability checks, not independent replications. Scores are conditional on observed March temperatures in test years, so they test bloom-date prediction given that year's temperature, not a forecast of future temperature and bloom date jointly.

**Models:** (1) the station/taxon-specific linear regression on observed March temperature used in H53; (2) a single tanh bloom-time curve; (3) the same curve plus a March-temperature anomaly; (4) a smooth blend of two tanh curves; and (5) that two-phase curve plus the anomaly. Anomaly is observed March temperature minus a linear temperature trend estimated on the training years only. Two-phase midpoint candidates are placed at 40%, 50%, and 60% of training chronology, with transition scales of 3, 8, or 15 years; AICc chooses among them using training records. The nonlinear sigmoid fits use bounded multistart least squares. These are empirical curves inspired by the paper and teammate report, not the generalized-logistic CO2 state equation.

**Results:** Median held-out RMSE / predictive $R^2$ by training cutoff were:

| Cutoff | Linear March | One sigmoid | One sigmoid + temp anomaly | Two-phase sigmoid | Two-phase + temp anomaly |
|---|---:|---:|---:|---:|---:|
| 1980 | 3.49 / 0.462 | 5.73 / −0.257 | 4.52 / 0.184 | 8.47 / −1.765 | 5.66 / −0.635 |
| 1990 | 3.18 / 0.427 | 32.98 / −49.905 | 5.56 / −0.788 | 49.62 / −107.168 | 20.70 / −18.180 |
| 2005 | 4.08 / 0.288 | 5.32 / −0.089 | 4.55 / 0.141 | 5.89 / −0.191 | 4.46 / 0.266 |

Adding the anomaly lowered paired median RMSE relative to the same sigmoid without it in every window: from 5.73 to 4.52, 32.98 to 5.56, and 5.32 to 4.55 days for the one-curve version; and from 8.47 to 5.66, 49.62 to 20.70, and 5.89 to 4.46 days for the two-phase version. However, linear March regression remained the better median predictor in all three cutoffs. It had the lowest training AICc in 97 of 100 station-stage-taxon-fold comparisons. Two-phase plus temperature beat linear March in 5/28, 9/36, and 12/36 paired groups across the three windows. Several tanh forecasts were extreme, especially with training through 1990, and predictive $R^2$ was strongly negative; this is evidence of extrapolation instability, not forecast skill.

**Interpretation and next decision:** Annual March-temperature anomalies improve the sigmoid fits relative to trend-only versions, matching the teammate report's identified limitation. That improvement does not rescue the structural model against the linear temperature benchmark. The test therefore provides the intended piecewise exploration and a useful negative predictive result. Keep the piecewise curves exploratory; do not infer a climate regime change or tipping from their chosen breakpoints. If continuing this line, prioritize the more stable H55 coefficient-ramp model and parameter-stability/uncertainty checks rather than expanding the two-sigmoid search. This is chronological within-station evaluation, not leave-one-station-out transfer.

**Files:** `scripts/species_piecewise_temperature_test.py`, `data/species_piecewise_temperature_scores.csv`, and `data/species_piecewise_temperature_predictions.csv`. `docs/report.tex` unchanged.

### H58: Species-stratified LOSO offers little overall gain from smooth parameter ramps — 2026-12-02

**Question:** Does a smooth phase change in bloom level, time trend, and temperature sensitivity improve transfer to a station excluded from fitting?

**Design:** Used the common-case rows in `station_year_weather_jma.csv`, joined to annual first/full-bloom target taxa, and fit separate species groups and bloom stages. Twenty physical stations contributed 21 station-by-taxon cohorts (17 Somei-yoshino and four Ezo-yamazakura/Sargent; Iwamizawa contributes records to both cohorts). Each outer fold held out a whole station within its assigned-taxon group. The reference model was refit on the same records as pooled February–March temperature plus latitude. A second model added a common linear time trend. The phase-ramp model adds a smooth logistic shift to the bloom-date level, time trend, and temperature slope. Its midpoint candidates (training-year quantiles 0.35/0.50/0.65) and scale candidates (3/8/15 years) were selected by inner leave-one-station-out RMSE on outer-training stations only. Predictive $R^2$ is calculated within each held-out station. No held-out station records contributed to model coefficients or transition selection.

**Results:** Median held-out station RMSE / predictive $R^2$ across the 21 station-taxon cohorts were:

| Bloom stage | Pooled temperature + latitude | Linear temperature + latitude + year | Phase ramp |
|---|---:|---:|---:|
| First bloom | 4.382 / 0.343 | 4.244 / 0.420 | 4.283 / 0.401 |
| Full bloom | 4.713 / 0.114 | 4.662 / 0.085 | 4.856 / 0.094 |

The ramp beat the pooled baseline in 15/21 first-bloom and 13/21 full-bloom station folds, but median paired RMSE changes were small (−0.107 and −0.272 days). Against the trend-enhanced linear model, it won 11/21 folds for each stage, with median paired RMSE changes of −0.008 days (first) and −0.065 days (full). Thus the ramp does not show a consistent transfer advantage.

**Taxon and transition caveats:** Within the 17 Somei-yoshino station cohorts, phase-ramp RMSE was 4.192/4.187 days (first/full), close to the linear trend model at 4.080/4.252. The four Ezo/Sargent cohorts had much poorer transfer: phase-ramp RMSE 12.297/12.751 days and median predictive $R^2$ −5.876/−6.280. These groups are geographically separated, and four held-out stations are too few to isolate a taxon effect. Inner selection favored a midpoint near 1999 for most Somei folds; Ezo/Sargent selected midpoints near 1978 or 1999. These are tuning outcomes, not evidence of a common regime change. After selecting the transition, each ramp was refit on the complete outer-training set. Do not assign biological meaning to these dates.

**Interpretation:** This is the intended species-aware transfer test of smoothly changing parameters. It finds no clear overall held-out advantage for the phase ramp over pooled linear temperature models. It is not a tipping-point test and does not reproduce the paper's coupled CO2 dynamics. The baseline was refit on the same complete-case monthly-weather records for a matched comparison; its scores therefore need not equal the earlier daily-coverage-gated LOSO benchmark. The species-stratified scores are observational transfer summaries, not causal species comparisons.

**Files:** `scripts/loso_species_phase_ramp.py`, `data/loso_species_phase_ramp_scores.csv`, and `data/loso_species_phase_ramp_predictions.csv`. `docs/report.tex` unchanged.

### H59: Phase-wise results written into the report with figures — 2026-12-03

**Change:** Added Section 8, "Phase-wise parameter changes", to `docs/report.tex`. It states the Sunny, Balakrishnan & Kurths (2023) parameter-ramp model, the bloom-date adaptation (Eq. 4: intercept, trend and March slope each shifted by logistic ramps), and the four held-out tests: Kyoto ramps (H55, table), tanh solution at 74 stations (H46), temperature-coupled phase sigmoids (H57) and species-stratified LOSO ramps (H58). Abstract and Summary each gained one sentence. No teammate work is described.

**Figures:** `scripts/plot_piecewise_results.py` reads only saved outputs, except that the Kyoto panel refits the H55 model with its own functions to draw the time-varying slope; it reproduces the saved held-out RMSE values. At the 1980 cutoff, the two-transition fit selected a 40-year second ramp, so its slope path drifts over a century rather than stepping.

**Checks:** All quoted numbers were recomputed from the score CSVs. A local Tectonic build of the report completed with no errors or undefined references; the only overfull boxes are in pre-existing lines. Ledger rows CL31–CL34 added; CL29–CL30 now point to §8.2.

**Housekeeping:** `FINAL_REPORT_BRIEF.md`, `FINAL_REPORT_PLAN.md` and `professor_note_draft.md` were deleted at the user's request, and references to them were updated.

**Next:** Algorithm 1 on the smoothed Kyoto Aono record (`piecewise_review.md` §4).

### H60: The paper's Algorithm 1 on the long Kyoto record finds smoothing-dependent phases that fit noise equally well — 2026-12-03

**Question:** If Algorithm 1 of Sunny, Balakrishnan & Kurths (2023) is run as written on the one series resembling their CO2 curve, the 785-date Aono Kyoto record (812–2010), do its growth phases carry information?

**Method:** `scripts/kyoto_algorithm1_phases.py`. Cubic smoothing spline (penalty set by a smoothing scale P of 30, 50, 100 or 150 years); dD/dt from the spline; phase boundaries at local minima of |dD/dt| (each phase holds one rate peak; phases under 10 years merged); per phase, fit dD/dt = A0 + rD − (r/K)D² and convert to the tanh solution (tan form if no real roots), with the inflection year chosen by least squares. Surrogates: 200 permutations of DOY across the observed years at P = 50 and 100. Holdout: rerun on 1850–1950 data and extrapolate the last phase to 1951–2010.

**Results:** 66/50/21/13 phases at the four scales. A boundary at 1830–1837 appears at every scale; 8 of the 12 boundaries at 150 years have a match within ±10 years at every other scale. At P = 100, modern phases are 1833–1854, 1854–1913, 1913–1965 and 1965–2010; the last phase's lower equilibrium is 82.9/93.9/85.9/87.9 DOY across scales, and at P = 150 the 1837–2010 phase has its peak rate at 2010 (no inflection yet). Per-phase curves match the smoothed series with R² ≈ 0.999. Shuffled data give the same curve fit, quadratic R² 0.916–0.942 (P = 50; Kyoto 0.934) and 0.923–0.953 (P = 100; Kyoto 0.960), and 44–54 / 23–32 phases (Kyoto 50 / 21). Holdout RMSE (60 years) was 5.5/5.6/5.2 days for the last phase at P = 50/100/150 and 26.6 at P = 30, against 5.0 for a 1851–1950 linear trend and 6.9 for the 1921–1950 mean; all biased late.

**Interpretation:** Good per-phase fits are produced by the method itself. Beyond the onset of the modern advance in the 1830s, the phase structure is not distinguishable from noise, and the extrapolated equilibrium is not identified. μ and μc were not estimated: phases are stitched as steps and the smoothed curve contains no information on switching speed.

**Report:** Added §8.5 with three figures (`plots/piecewise/kyoto_algorithm1_*.png`, drawn by `scripts/plot_piecewise_results.py`) and updated §8.6 and the abstract. Ledger rows CL35–CL37. Local Tectonic build succeeds.

### H61: Chill-threshold pilot — winter warming delays bloom above about 7 °C and a hinge predicts warm winters better — 2026-12-03

**Question:** Pre-specified in `docs/chill_threshold_study_plan.md` (committed before fitting). Does the sign of the winter-temperature effect on Somei-yoshino bloom switch between cold and warm stations, where does it switch, and does a winter term improve prediction of held-out warm winters?

**Method:** `scripts/chill_threshold_pilot.py`. There are 17 stations (1,149 first-bloom seasons) with JMA daily means and the annual Somei-yoshino taxon. Models compared:

- M0: forcing F only (30-day mean ending at the mean bloom date).
- M1: M0 plus Dec–Jan mean Tw.
- M2: M0 plus a hinge in Tw, with θ on a 4–10 °C grid.
- M3: a log-linear chill–forcing requirement predicted by first passage of GDD.

Switch points are S1 (station β_W regressed on station mean Tw) and S2 (pooled hinge), each with 2,000 station bootstraps. Validation uses three holdouts: the warmest 20% of winters per station, the coldest 20%, and training on seasons up to 1995.

**Results:**

- **Sign.** β_W > 0 at all 6 warm stations (mean Tw ≥ 7 °C; range 0.14 to 2.24 d/°C) and < 0 at all 5 cold stations (< 3 °C; range −0.14 to −1.13).
- **Switch point.** S2 = 7.5 °C (5.25–8.0); the slope is −0.36 below and +2.62 d/°C above. S1 = 2.97 °C (0.87–4.68), below the pre-specified 4–10 °C range.
- **Warm-winter holdout.** M2 cut median warm-station RMSE by 1.42 d for first bloom (4.77 → 3.22, 5/6 stations) and 1.92 d for full bloom (6/6), with no loss beyond 0.3 d at cold stations.
- **Other holdouts.** M1 alone hurts cold-winter holdouts (+1.22 d), and M3 helps cold stations chronologically.
- **Sensitivity.** Full bloom, a year term and a Nov–Jan window move S2 between 7.0 and 9.25 °C.

**Interpretation:** The results meet the pre-specified decision rule, which says to proceed to the full network. This is still a pilot with 6 warm stations; Tw–F correlation and forcing nonlinearity are not yet ruled out.

**Files:**

- `data/chill_pilot_{station_seasons,scores,station_slopes,switch,summary}.csv`
- `plots/chill_pilot/chill_threshold_pilot.png` (drawn by `scripts/plot_chill_pilot.py`)

`docs/report.tex` is unchanged.

**H61 follow-up (data step):** Added `scripts/fetch_jma_daily_full_network.py` for the 64 Somei-yoshino stations with ≥ 20 seasons that have no JMA daily weather yet. It finds each station's prefecture code from JMA's prefecture pages, then fetches daily mean temperature for Nov–May, 1952–2024, one request per second, resumably. A single test (Tokyo, Nov 1952, 30 days) parsed correctly. The full fetch is run by the user and is not yet done.

**H61 data step done (2026-12-03):** The page-by-page fetch was stopped after 123 station-months. The user downloaded daily mean temperature for all 64 stations by hand from JMA's bulk download page in 6 batches (`data/raw/jma_obsdl/batch1–6.csv`; steps in `docs/jma_bulk_download_steps.md`). `scripts/read_jma_obsdl.py` rebuilds `data/jma_daily_full_network_obsdl.csv`, which is not committed because of its 66 MB size.

- **Coverage.** All 64 stations are present for Nov 1952 – May 2024, with 968,317 normal-quality days.
- **Agreement with the page fetch.** On 6,124 overlapping days the two sources agree exactly.
- **Short records.** Four stations start late: Tateyama in May 1968 (57 seasons), Fukue in May 1962 and Nobeoka in Nov 1961 (63 each), and Shinjo in Nov 1957 (67).
- **Homogeneity breaks.** 21 stations have one in the window: a relocation or instrument change, from JMA's homogeneity number. The pilot ignored these. Before the full-network fit, decide whether to add a step at each break as a sensitivity check; log it as a deviation if so.

### H62: The chill threshold holds on the full network of 81 Somei-yoshino stations — 2026-12-03

**Question:** The pre-specified chill-threshold study (H61), rerun on all stations with JMA daily weather.

**Method:** `scripts/chill_threshold_full.py`, using the pilot functions unchanged plus a faster pooled-hinge bootstrap that reproduces the pilot exactly. Cohort: 81 stations and 5,097 first-bloom seasons. Sensitivity (fixed before fitting, commit `d670114`): stations split at homogeneity breaks into 90 units. Breaks are taken from the bulk download's homogeneity number for the 64 new stations and from JMA relocations with status 3 for the pilot stations.

**Results:**

- **Sign of the winter effect.** β_W > 0 at all 22 warm stations and < 0 at all 20 cold ones.
- **Switch point.** The pooled hinge puts it at 7.5 °C (5.5–8.0) for first bloom and 7.0 °C (5.25–7.75) for full bloom. Below it the slope is −0.26 d/°C; above it, +2.83. The straight-line spatial crossing is lower: 3.8 °C (3.1–4.4) for first bloom and 3.1 °C for full bloom.
- **Warm-winter holdout.** The hinge model cuts median warm-station RMSE by 1.05 days for first bloom (19/22 stations) and 1.40 days for full bloom (22/23), with no loss beyond 0.14 days at cold stations.
- **Homogeneity sensitivity.** Hinge at 7.0 °C; RMSE gains of 1.00 and 1.45 days.

**Interpretation:** The pilot's findings replicate with intervals about half as wide. H1 and H3 hold. H2 holds for the hinge, while the straight-line crossing again falls below 4 °C because station slopes are flat until about 4 °C and rise steeply above about 7 °C.

**Open:**

- The influence of the three subtropical islands has not been checked.
- Tw–F correlation is not yet addressed.
- The full text of Hsu, Yun & Kim (2023) has not been read.
- `report.tex` is unchanged.

**Files:**

- `data/chill_full_{breaks,station_seasons,scores,station_slopes,switch,summary}.csv`
- `plots/chill_full/chill_threshold_full.png`

A one-line fix in `chill_threshold_pilot.run_validation` drops test units with no training seasons before computing forcing. It does not change any pilot output.

**Report (2026-12-03):** Added §9 "Does a warm winter delay bloom?" to `report.tex`: Eq. 5, the figure `images/chill_threshold_full.png`, Table 6, and one sentence each in the abstract, data section, summary and limitations. Ledger rows CL38–CL40. Local Tectonic build succeeds with no undefined references.

### H63: Exploratory checks — the winter bend survives curved forcing; its location depends on the island stations — 2026-12-03

**Question:** Two checks declared before running (commit `0155b59`). E1 drops Hachijojima, Miyakejima and Tanegashima. E2 replaces linear forcing with a cubic.

**Method:** `scripts/chill_threshold_checks.py`, self-tested against `chill_full_switch.csv`.

**Results:**

- **E2 (cubic forcing): passes.** θ = 7.5/7.0 °C for first/full bloom. The warm-holdout gain is 0.93/1.42 days.
- **E1 (no islands): fails the declared location criterion.** θ = 5.75 °C (5.25–7.0) for first bloom and 6.0 °C (4.98–7.0) for full, against the pre-set 6.5–8.5 °C. The slope above the bend is gentler (+1.25/+1.78 d/°C).
- **E1 on prediction: passes.** The warm-holdout gain is still 0.76/1.20 days, with intervals excluding 0.
- **Sign pattern:** holds in both checks (19/19 warm stations positive, 20/20 cold negative without islands).

**Interpretation:** The bend is not an artefact of spring-forcing curvature. Its location is pulled up by the three subtropical islands. Mainland evidence puts it near 6 °C, so the report now gives about 6–7.5 °C.

**Report:** §9 text and Table 6 (two new rows); abstract and summary changed from 7.5 °C to 6–7.5 °C. Ledger rows CL41–CL42; CL39 caveat updated.

### H64: Are there regular cycles in the Kyoto 1,200-year record? Spectrum against surrogates — declared 2026-12-09

**Question:** In the dD/dt-versus-D view (Fig. alg1-space), the smoothed record before 1833 makes several loops. Any rise and fall in a smoothed series draws a loop in that view, so loops alone are not evidence of a cycle. This check asks whether the dates hold a repeating period stronger than noise with the same sampling produces.

**Design (fixed before running):**

- **Data:** Aono full-bloom DOY (785 dates, 812–2010).
- **Primary window:** 812–1829 (before the 1830s boundary found at every Algorithm 1 scale), mean removed.
- **Secondary window:** 812–2010, with a hinge trend removed (flat before 1830, linear after).
- **Spectrum:** Lomb–Scargle periodogram (handles the uneven years), normalised power, periods 20–500 years on a log-spaced grid of 400.
- **Nulls, 2,000 surrogates each, seed 20261209:**
  - N1 white: DOY shuffled across the observed years.
  - N2 red: AR(1) on an annual grid, lag-1 correlation estimated from consecutive-year pairs in the window, variance matched, sampled at the observed years.
- **Tests:**
  - Pointwise 95th and 99th surrogate percentiles at each period.
  - A global test using the maximum power over all periods, compared with the surrogate maxima. This controls for looking at 400 periods at once.
- **Decision rule:** a cycle is claimed only if the global test gives p < 0.05 against **both** nulls in the primary window. A period that only passes pointwise is reported as "not distinguishable from noise".
- **Limitation, stated up front:** AR(1) captures only year-to-year memory. Climate also has slower, century-scale variability, which would make long-period peaks easier to pass than they should be, so a pass at periods above about 200 years would need care.

**Script:** `scripts/kyoto_spectrum_cycles.py`.

**Results (2026-12-09):**

- **Declared test: passes.** In 812–1829, the strongest period is **about 166 years**, and its power beats the global 95% threshold of both declared nulls: shuffled years p = 0.001; AR(1) red noise p = 0.007, with lag-1 = 0.10 from 471 consecutive-year pairs. The secondary window (812–2010, hinge trend removed) gives about 174 years (p = 0.002 / 0.010).
- **Size:** the fitted sinusoid is ±1.8 days against a year-to-year SD of 6.5 days. It explains about 4% of the variance.
- **Exploratory, added after the declared result:**
  - **Long-memory null fails it.** Against power-law noise with the slope fitted to the record's own spectrum (β = 0.59), the peak is ordinary: global p = 0.76 (0.90 for the secondary window).
  - **Halves.** In 812–1319 (188 dates) and 1320–1829 (432 dates) the 166-year sinusoid has a similar timing: the first late maximum is at 857 and 1351, which match the whole-record fit. But its amplitude is 1.3 and 2.0 days, and the earlier half's own strongest period is 488 years, not 166.

**Interpretation:** There is a slow quasi-regular wobble of about ±2 days with a spacing of roughly 165 years. It is stronger than shuffled or short-memory noise. But random variability with long (century-scale) memory produces peaks this strong routinely, and the earlier, sparser half does not show the period clearly. So the record does not show a demonstrated regular cycle. The loops in the dD/dt–D view reflect these slow ups and downs, not a periodic oscillation.

**Files:** `scripts/kyoto_spectrum_cycles.py`, `scripts/plot_kyoto_spectrum.py`, `data/kyoto_spectrum_cycles{,_summary,_halves}.csv`, `plots/piecewise/kyoto_spectrum_cycles.png`. `report.tex` is unchanged.

### H65: Is winter warming starting to cancel spring warming, and where would it under further warming? — declared 2026-12-09

**Question:**
- **A:** If warm winters delay bloom above the switch (H62), has winter warming already slowed the advance of bloom at warm stations, compared with cold ones?
- **B:** Under uniform further warming, which stations does the fitted model expect to keep blooming earlier, and which to stop?

**Data:** The H62 full-network Somei-yoshino panel, primary variant (Tw = Dec–Jan mean; F = 30-day mean before the station's mean bloom DOY). First and full bloom, stations with at least 20 seasons, 1953–2024. Station groups are as before: warm means station mean Tw ≥ 7 °C, cold means < 3 °C.

**Models:** Pooled M0 (station intercepts + F) and pooled M2 (+ Tw + hinge at θ, with θ on the 4–10 °C grid), both fitted to all seasons. Uncertainty comes from 2,000 station bootstraps that refit θ and the coefficients. Seed 20261209.

**A: tests**

- **A-desc (descriptive):** each station's share of seasons with Tw above the fitted θ, in 1953–1987 and in 1988–2024. Shown as a map.
- **A1, the primary test:** take each station's M0 residuals, the part of bloom date that spring temperature does not explain, and compute their linear trend in days per decade.
  - If winter warming is cancelling spring warming, this residual trend is positive (bloom later than spring warmth predicts) at warm stations and not at cold ones.
  - Statistic: median residual trend at warm stations, and the warm − cold difference in medians, with station-bootstrap 95% CIs.
- **A1 check:** the same trends from M2 residuals. If the winter term is the cause, the warm-station residual trend should shrink towards 0.
- **A2, decomposition (descriptive):** per station, split the bloom trend into
  - a spring part: βF × trend(F);
  - a winter part: the trend of β1·Tw + β2·max(0, Tw − θ);
  - and compare their sum with the observed trend.

**A: decision rule**

- **"Cancelling detected"** needs all three of:
  1. the A1 warm median > 0 with its CI excluding 0, in both stages;
  2. the warm − cold difference CI excluding 0, in both stages;
  3. the M2 residual trend at warm stations closer to 0 than the M0 one.
- **"Partial"** if this holds for one stage only.
- **Otherwise "not detected"**, and the report would say the advance has not yet visibly slowed.
- **Stated caveat:** a residual trend can also come from urban warming, tree ageing or observer changes. That is why the M2 check is part of the rule.

**B: what-if warming**

- **Shift:** every daily temperature is raised by Δ = 0.5, 1, 1.5, 2, 2.5 and 3 °C, so Tw and F both rise by Δ.
- **Predicted change in bloom date per station** is the mean over its observed seasons of M2(shifted) − M2(observed). M0 gives the same with no winter term.
- **Reported:**
  - the change at each station, with bootstrap CIs;
  - the stations where M2 predicts later bloom with the CI above 0 (turnaround);
  - the share of shifted seasons with Tw above the warmest observed season in the network (an extrapolation flag).
- **No pass/fail:** B is a sensitivity map of the model's implication, not a forecast.
- **Simplifications, stated up front:**
  - uniform warming;
  - the forcing window stays fixed, although bloom itself would move;
  - no chill failure or cultivar change.

**Sensitivity:** A1 and B are repeated without Hachijojima, Miyakejima and Tanegashima, since H63 showed the islands move θ.

**Script:** `scripts/winter_cancel_whatif.py`.

**Results (2026-12-09):** The fit reproduces H62 (first bloom θ = 7.5 °C; Tw slope −0.26 below and +2.83 above; βF = −3.35 d/°C).

**A: cancelling detected, by the declared rule, in both stages and in both variants (all stations; no islands).**

Group medians, first / full bloom, in days per decade; 95% CIs from 2,000 station bootstraps:

| | Warm stations (22 / 23) | Cold stations (20) |
|---|---|---|
| Leftover trend after spring warming (M0 residual) | +0.20 [0.13, 0.50] / +0.33 [0.14, 0.68] | −0.32 / −0.63 |
| Warm − cold difference in that leftover | +0.52 [0.33, 0.83] / +0.96 [0.60, 1.34] | |
| Leftover after adding the winter term (M2) | −0.03 [−0.14, 0.17] / +0.01 [−0.16, 0.22] | −0.26 / −0.55 |
| Spring-warming part of the trend | −1.17 / −1.07 | −0.71 / −0.57 |
| Winter-warming part of the trend | +0.23 [0.15, 0.41] / +0.40 [0.24, 0.51] | −0.04 / −0.03 |
| Observed trend | −0.76 / −0.64 | −1.07 / −1.28 |

- **Station signs:** the M0 leftover trend is positive at 19/22 warm stations (first bloom) and 20/23 (full bloom).
- **Without the three islands:** the numbers are similar. The warm leftover is +0.25 / +0.33, and the warm − cold difference is +0.56 / +0.96.
- **Warm winters became common:** the median warm station's share of winters above 7.5 °C rose from 35% in 1953–1987 to 78% in 1988–2024. Cold and middle stations stayed at 0%.
- **Raw trends alone don't show it:** the observed trends of warm and cold stations do not differ clearly (difference CI includes 0). Spring warmed more at warm stations, which hides the winter effect unless the trend is split into parts.
- **Not fully explained:** cold stations keep a negative leftover even under M2 (−0.26 / −0.55), so the M2 warm − cold difference stays positive (+0.23 [0.04, 0.45] / +0.56 [0.25, 0.87]). The winter term explains the warm-station leftover, but not all of the contrast between the groups.

**B: what-if warming (all stations, first bloom).**

- **No turnaround:** no station is predicted to bloom later with its CI above 0, at any Δ up to 3 °C.
- **Spring warming alone (M0)** gives −3.3, −6.6 and −9.9 days at +1, +2 and +3 °C.
- **Cold stations, with the winter term (M2):** about −3.6, −7.2 and −10.8 days. The small extra advance comes from the −0.26 slope below the switch.
- **Warm stations, with the winter term:** the advance shrinks to about −1 to −2 days at +2 °C. At the warmest stations (Hachijojima, Miyakejima, Tanegashima, Shiomizumaki, Kagoshima) it is −1.0 to −1.4 days, with upper CIs of −0.03 to +0.73, so no change cannot be ruled out there.
- **Network medians:** −5.9 days (M2) against −6.6 (M0) at +2 °C; −7.5 against −9.9 at +3 °C.
- **Full bloom:** at +2 °C there are 69 of 81 stations with CIs clearly earlier, against 77 for first bloom.
- **Extrapolation:** at the warmest stations, up to 63% of the warmed seasons at +2 °C, and 90% at +3 °C, lie above the warmest winter observed anywhere in the network (14.3 °C). Results there are extrapolation.

**Interpretation:**

- **A:** At stations whose winters average 7 °C or more, warmer winters have already taken back about 0.2–0.4 days per decade of the 1.1–1.2 days per decade that spring warming gave. That is about a fifth to a third. Since 1988 most of their winters have been above the switch.
- **B:** The model implies that further warming slows the advance at warm stations towards zero, but does not reverse it within the observed range.

All of this is association within the fitted model. Urban warming, tree ageing and observer changes are not separated out.

**Files:**
- scripts: `scripts/winter_cancel_whatif.py`, `scripts/plot_winter_cancel.py`;
- data: `data/winter_cancel_{station,summary,fits}.csv`, `data/winter_whatif_station.csv`;
- figures: `plots/chill_full/winter_cancel.png`, `plots/chill_full/winter_whatif.png`.

`report.tex` is unchanged.

### H66: Why does warmth before bloom lengthen flowering while warmth during bloom shortens it? — declared 2026-12-10

**Question:** Report §5 / Table 2 shows that warmth from November to first bloom goes with a longer bloom period (+0.52 days/°C), while warmth between first and full bloom goes with a shorter one (−0.24). That was on 20 stations with year-adjusted station slopes. The walkthrough offers an untested reading: a warm pre-bloom season brings first bloom earlier, into cooler days, so the flowers open more slowly. This test checks that reading on the full network.

**Data:**
- Somei-yoshino station-years where both stages are Somei-yoshino.
- Duration = full-bloom date − first-bloom date, in days.
- Daily mean temperature, 1 Nov–31 May: the H62 sources, at quality 8 only.
- Stations need at least 20 seasons with every window complete (≥ 90% of days present).

**Temperatures per season:**
- **T_pre:** mean from 1 Nov to the day before the station's median first-bloom date. This is a climatological window, so its dates are the same every year.
- **T_during:** mean from the station's median first-bloom date to its median full-bloom date. Also climatological, as in Table 2.
- **T_after:** mean of the 4 days starting on that year's actual first-bloom date, i.e. the conditions the opening flowers meet. It has a fixed length, so a longer bloom period cannot raise it simply by extending into later, warmer days.

**Models:** per-station OLS with a linear year term (year-adjusted). Group statistics are the median over stations with 95% CIs from 2,000 station bootstraps (seed 20261210), plus a sign test on the station slopes.

**Tests:**

- **T1, replicating Table 2:** duration ~ T_pre + year, and duration ~ T_during + year, as separate fits.
- **T2, warmth while flowering:** duration ~ T_after + year. Predicted slope < 0.
- **T3, the earlier-into-cooler link:**
  - first-bloom DOY ~ T_pre + year, predicted < 0;
  - T_after ~ first-bloom DOY + year, predicted > 0 (a later bloom meets warmer days).
- **T4, mediation:** compare the T_pre slope in duration ~ T_pre + year with the T_pre slope in duration ~ T_pre + T_after + year. If the walkthrough reading is right, most of the T_pre effect runs through T_after, so the slope shrinks.

**Decision rule (all in the median-over-stations sense):**

- **"Supported"** needs all three:
  1. the T1 T_pre slope > 0, with its CI excluding 0;
  2. the T2 T_after slope < 0, with its CI excluding 0;
  3. a T4 reduction of at least 50% of the T1 T_pre slope, with the CI of the median reduction excluding 0.
- **"Partly supported"** if conditions 1 and 2 hold but 3 fails. Pre-bloom warmth would then lengthen bloom by some other route, and the report's reading would need changing.
- **"Not supported"** if condition 1 or 2 fails.
- **Also reported:** T3, as a check that the links in the chain exist.

**Sensitivity:**
- T_after over 7 days instead of 4;
- excluding the three island stations.

**Secondary, prediction:** hold out each station's last 15 seasons. Compare duration ~ year with duration ~ year + T_pre + T_after, and report the median RMSE change with a station-bootstrap CI. This has no pass/fail.

**Script:** `scripts/duration_mechanism.py`.

**Results (2026-12-10):** 81 stations, 5,023 seasons, median duration 6 days. Medians over stations, with 95% station-bootstrap CIs.

- **T1 replicates Table 2 on 81 stations:**
  - T_pre slope +0.69 days/°C [0.58, 0.93], positive at 76/81 stations;
  - T_during slope −0.25 [−0.31, −0.19], negative at 77/81.
- **T2:** the T_after (4-day) slope is −0.45 [−0.48, −0.44], negative at **81/81** stations.
- **T3, the chain links exist:**
  - 1 °C warmer before bloom means first bloom 3.4 days earlier [2.7, 4.0], at 76/81 stations;
  - each day later the first bloom falls, the following 4 days are 0.11 °C warmer [0.08, 0.12], at 78/81.
- **T4, no mediation:**
  - holding T_after fixed, the T_pre slope is +0.82 [0.66, 0.95];
  - the median reduction is −0.003 [−0.056, 0.063], about 0% of the T1 slope.
  - Multiplying the chain links gives about 3.4 × 0.11 × 0.45 ≈ 0.17 days/°C, a quarter of the effect at most. In the data even that is offset, because warm pre-bloom seasons tend to have warm after-bloom days too.
- **Verdict by the declared rule: "partly supported"**, in all three variants (7-day T_after: reduction 7%; no islands: 0.5%). Both effects are real and widespread, but the proposed reason — an earlier bloom meeting cooler days — does not explain the lengthening.
- **Prediction (secondary):** adding T_pre and T_after cuts held-out RMSE on each station's last 15 seasons from 2.24 to 1.86 days. The median change is −0.40 [−0.49, −0.29], better at 72/81 stations; the 7-day version gives −0.45.

**Exploratory, added after the declared result:** split T_pre into Dec–Jan and 1 Feb → median first bloom, fitted together with T_after (`duration_mechanism_split.csv`).

| | All stations | Cold (< 3 °C) | Middle | Warm (≥ 7 °C) |
|---|---|---|---|---|
| Feb → first bloom slope | +0.64 [0.48, 0.74], positive at 72/81 | +0.00 | +0.72 | +0.89 |
| Dec–Jan slope | +0.11 [0.09, 0.21] | +0.04 | +0.11 | +0.31 |

The lengthening comes mainly from late-winter and early-spring warmth, and only where winters are mild. It is absent at the cold northern stations, which bloom in late April–May.

**Interpretation:** The report's description stands: warmer before bloom → longer, warmer during bloom → shorter. But the explanation offered for it is not supported and should not be used. One reading consistent with the exploratory split, still untested: a warm February–March at mild-winter stations lets the most advanced buds open well before the rest, which spreads flowering out. Whether this links to the winter switch (H62), for example through uneven chill, is open.

**Files:**
- scripts: `scripts/duration_mechanism.py`, `scripts/plot_duration_mechanism.py`;
- data: `data/duration_mechanism_{panel,station,summary,holdout,split}.csv`;
- figure: `plots/duration/duration_mechanism.png`.

`report.tex` is unchanged.

### H67: Does the Kuroshio path add anything to bloom prediction beyond air temperature? — declared 2026-12-10, before any Kuroshio data was downloaded

**Question:** The report's Limitations promise sea-surface / Kuroshio work. The narrowest testable form: does the state of the Kuroshio off Tokai (large meander or not) explain bloom-date residuals at Pacific-coast stations, once the H62 hinge model (spring forcing + winter switch) has used local air temperature?

**Expectation stated up front:** the ocean most likely acts on trees through air temperature, which is already in the model, so a null result is the most likely outcome. This test can show whether there is anything extra. It cannot show that there is no ocean effect at all.

**Kuroshio data (JMA "黒潮の数か月から十年規模の変動（流路）" page; the user downloads both files):**
- `kuro_slat.txt`: monthly southernmost latitude of the Kuroshio path off Tokai (136–140°E), 1961–2025.
- `ksur.txt`: monthly Kushimoto − Uragami sea-level difference, 1961–2025.
- The official large-meander periods listed on the page:
  - 1975-08–1980-03;
  - 1981-11–1984-05;
  - 1986-12–1988-07;
  - 1989-12–1990-12;
  - 2004-07–2005-08;
  - 2017-08–2025-04.

**Predictors per bloom season s (Dec of s−1 to Mar of s):**
- **K_lat (primary):** mean southernmost latitude, reversed in sign so that higher = more meander-like, then standardised.
- **K_meander (secondary):** share of the 4 months inside an official meander period. Seasons from 1966.
- **K_tide (secondary):** mean Kushimoto − Uragami difference, standardised.

**Station groups, fixed now from map position only:**
- **Exposed (9):** open Pacific coast and Izu islands along the Kuroshio path from Cape Shiono to Choshi. These are Shiomizumaki, Owase, Hamamatsu, Shizuoka, Oshima, Miyakejima, Hachijojima, Tateyama and Choshi.
- **Exposed-wide (secondary, 14):** the 9 above plus the bay and urban stations Wakayama, Tsu, Nagoya, Yokohama and Tokyo.
- **Control:** all other stations in the H62 panel.

**Outcome:** residuals from the H62 M2 hinge model (pooled, station intercepts, θ refitted), first and full bloom, seasons 1962–2024.

**Primary test, a difference-in-differences across seasons:**
- For each season, d_s = mean residual at exposed stations − mean residual at control stations. Subtracting the control group removes nationwide year effects.
- Regress d_s on K_lat. Inference uses a moving-block bootstrap over seasons (block 5, 2,000 resamples, seed 20261211), because meander states last several years.

**Air-temperature route (descriptive):** the same difference-in-differences regression with Tw and F anomalies in place of residuals, to show whether the Kuroshio state moves local air temperature at exposed stations.

**Secondary, prediction:**
- Fit M2 + K_lat × exposed on seasons up to 2000, then predict 2001–2024 at the exposed stations.
- Report the per-station RMSE change against M2.

**Decision rule:**
- **"Adds information"** needs both:
  1. the primary slope's CI excludes 0 for both first and full bloom;
  2. the held-out RMSE improves at ≥ 6 of the 9 exposed stations for both stages.
- **Otherwise "no added information detected".** The report would then replace the promise with this result and its power caveat.
- **Power caveat:** about 60 seasons and 6 meander episodes, so only moderate effects (about 1 day per SD) are detectable. The bootstrap CI width is reported as the detectable size.

**Script:** `scripts/kuroshio_residual_test.py`, written after the files arrive. The reader is fitted to the file format only, with no look at results.

**Results (2026-12-10):**
- **Data:** the user downloaded both files (`data/raw/kuroshio/`). The Dec–Mar index covers 60 of the 63 seasons from 1962 to 2024; the latitude series has a gap around 1993–1997.
- **Panel:** all 9 exposed stations are in it. Miyakejima has no test seasons after 2000 (the island was evacuated in 2000), so the holdout uses 8 stations.

**Primary test (exposed − control residual on K_lat, days per SD, block-bootstrap 95% CI):**

| Bloom stage | Slope | 95% CI | Seasons |
|---|---|---|---|
| First | +0.27 | [−0.18, +0.57] | 45 |
| Full | +0.48 | [−0.02, +0.83] | 45 |

**Secondary checks:**
- **K_meander:** first bloom +0.23 [−0.56, 1.00]; full bloom +1.12 [0.07, 2.21] days in meander winters.
- **K_tide:** −0.08 and −0.34, CIs include 0.
- **Exposed-wide (14 stations), K_lat:** first bloom +0.37 [−0.08, 0.59]; full bloom +0.46 [0.08, 0.71].
- **Air-temperature route:** in meander-like winters, exposed-minus-control Tw is +0.08 °C per SD [−0.03, 0.15] and F is +0.13 [−0.01, 0.25]. Both are small and their CIs include 0.
- **Holdout (fit ≤ 2000, test 2001–2024):** adding K_lat × exposed lowers RMSE at 8/8 stations in both stages, with median changes of −0.20 and −0.21 days.

**Decision by the declared rule: "no added information detected".** The primary CI includes 0 in both stages. The holdout condition is met, but the rule requires both conditions.

**Exploratory, added after the declared result: time-shift placebo for the holdout gain.** The concern was that the 2017–2024 meander falls wholly in the test period. Mean K_lat is similar in training and test seasons (−0.03 vs +0.04), and 200 time-shifted indices were compared with the real one:
- Improvement at ≥ 7/8 stations is common by chance: 16.5% of shifts for first bloom, 24% for full bloom.
- A median gain as large as the real one is rare: 2.0% of shifts in both stages.

**Interpretation:**
- **The declared result is null.** It replaces the report's promise with "tested; no added information detected at the declared standard".
- **There is a weak, consistent hint.** All primary slopes are positive, two secondary CIs exclude 0, and the held-out gain beats 98% of placebos. Together these suggest that in meander-like winters, Pacific-coast stations bloom a few tenths of a day later than local air temperature predicts.
- **Power and caution:** with 45 seasons and about 6 meander episodes, effects below about 0.5–0.8 days per SD cannot be resolved. The hint is not a finding and should not be reported as one.
- **No mechanism is tested here.**

**Files:**
- scripts: `scripts/kuroshio_residual_test.py`, `scripts/plot_kuroshio.py`;
- data: `data/kuroshio_{season_index,did,summary,holdout,placebo}.csv`;
- figure: `plots/kuroshio/kuroshio_residual_test.png`.

`report.tex` is unchanged.

**Report (2026-12-10):** H65–H67 added to `report.tex`.
- **Your Overleaf edit carried over:** the 9 December PDF's §8 opening wording ("We know how to model…", "We can then split…").
- **New sections:**
  - §5.1 with Table 3 and Fig. 4 (H66);
  - §9.1 with Table 8 and Fig. 15, and §9.2 with Fig. 16 (H65);
  - §10, the Kuroshio, with Fig. 17 (H67).
- **Updated:** the abstract, data section, summary and limitations. The Kuroshio "future work" sentence is replaced with the result and its power limit.
- **Numbering:** later figures and tables are renumbered by +1.
- **Records:** ledger rows CL43–CL48.
- **Build:** local Tectonic build succeeds (22 pages, no undefined references).

### H68: Is bloom becoming less responsive to spring warmth? Temperature sensitivity in 5-year pieces — declared 2026-12-10

**Question:** The supervisor's current instruction to the team is to work in pieces of 4–6 years. We estimate, piece by piece, how strongly bloom responds to spring temperature, and ask whether that response has weakened over 1953–2022. We also ask whether it weakened more at warm-winter stations, where H62/H65 show winter warming already acts against spring warming.

**Data:** the H62 full-network Somei-yoshino panel, first and full bloom.
- F = mean temperature over the 30 days before the station's mean bloom DOY.
- Tw = mean of December–January.
- Station groups use each station's full-period mean Tw: warm ≥ 7 °C, cold < 3 °C, middle otherwise.

**Pieces:**
- Primary: 14 non-overlapping 5-year windows, 1953–57 to 2018–22.
- Sensitivity: 4-year windows (1953–56 to 2019–22) and 6-year windows (1953–58 to 2017–22).
- Sliding 5-year windows are used only for drawing.

**Per piece and group:** pooled within-window regression D ~ station intercepts + β·F. This gives β, the days of bloom change per °C, using only year-to-year variation inside the piece. A station enters a piece if it has at least 3 seasons in it.

**Tests (CIs from 2,000 station-cluster bootstraps of the whole analysis, seed 20261212):**
- **S1 (primary):** at warm stations, the trend of β across pieces (WLS on piece mid-year, in days per °C per decade) is positive, i.e. sensitivity is weakening.
- **S2:** the warm − cold difference in that trend is positive.
- **S3, check on the cause:** repeat S1 with β_F estimated alongside Tw and the H62 hinge, max(0, Tw − θ) with θ = 7.5 / 7.0. If the weakening shrinks, it is linked to winter warming.

**Decision rule:**
- **"Weakening detected at warm stations"** if the S1 CI excludes 0 (positive) in both stages, with the same sign in the 4- and 6-year versions.
- **"Faster at warm than cold stations"** if the S2 CI also excludes 0 in both stages.
- **Otherwise "no clear change in sensitivity"**, reported as such.

**Stated limits:**
- The F window is fixed per station, so as bloom advances it drifts slightly relative to bloom.
- Five years carry little temperature variation, so per-piece β is noisy. That is why pieces are pooled within groups.
- These are associations.

**Script:** `scripts/window_sensitivity.py`.

**Results (2026-12-10):** 81 stations in each stage (warm 22/23, middle 39/38, cold 20). There are 14 five-year pieces per group, and per-piece β ranges from about −1 to −6 days/°C.

**The declared hypothesis fails in the opposite direction.** Sensitivity did not weaken: it **strengthened** (became more negative) in every group.

Trend of β in days per °C per decade, 5-year pieces, first / full bloom:

| Group | Trend | 95% CI |
|---|---|---|
| Warm | −0.21 / −0.13 | [−0.31, −0.09] / [−0.22, −0.01] |
| Middle | −0.17 / −0.10 | |
| Cold | −0.17 / −0.21 | [−0.26, −0.09] / [−0.29, −0.15] |

- **Pooled pieces:** from about −3 days/°C in the 1950s to about −4 by the 2010s.
- **4- and 6-year pieces:** same sign everywhere, between −0.04 and −0.35.
- **Verdict:** S1 is not met and S2 is not met. The declared fallback wording ("no clear change") does not fit, because the change is clear but in the other direction.

**Warm vs cold (S2), and the winter check (S3):**
- **First bloom:** the warm − cold difference is −0.04 [−0.17, 0.10].
- **Full bloom:** the difference is +0.09 [−0.03, 0.23], so the warm stations' strengthening is smaller.
  - With Tw and the hinge in the model, it becomes +0.27 [0.16, 0.39].
  - The warm-station full-bloom trend is then +0.06 [−0.03, 0.17], i.e. no strengthening once winter warming is accounted for.
- **First bloom with winter terms:** warm −0.16, cold −0.17, similar.

**Added after the declared result:**
- **Bug fix:** the hinge column was dropped where no season exceeds θ. It had made M_FW fail for cold stations.
- **Re-centred F window:** a 5-year version with F re-centred on each piece's own mean bloom date gives the same picture:
  - warm −0.20 / −0.15;
  - cold −0.24 / −0.28;
  - full-bloom warm − cold +0.13 [0.01, 0.27].
  
  So the drift of a fixed window is not the cause.

**Interpretation:**
- Over 1953–2022, a degree of spring warmth has come to move bloom by about a day more than it used to, at cold and warm stations alike.
- For full bloom, the warm stations' increase is smaller, and it vanishes once winter temperature is in the model. This is consistent with winter warming working against spring warming there (H65).
- One reading, not tested here: as bloom moves earlier into a part of the season that warms more slowly from day to day, each degree of extra warmth moves the heat-sum date further.
- Per-piece estimates swing widely (for example the 1978–82 and 2013–17 pieces are very negative), so single pieces should not be read on their own.

**Files:**
- scripts: `scripts/window_sensitivity.py`, `scripts/plot_window_sensitivity.py`;
- data: `data/window_sensitivity_{pieces,trends,sliding}.csv`;
- figure: `plots/window_sensitivity/window_sensitivity.png`.

`report.tex` is unchanged.

### H69: Why did bloom become more sensitive to spring warmth? Heat-sum expectation per piece — declared 2026-12-10

**Question:** H68 found that the days-per-°C response of bloom to spring temperature strengthened by about 0.2 days/°C per decade in every station group. Can simple heat-sum logic explain this? Suppose bloom occurs when ∫ from t0 to D of (T − Tb) dt reaches a fixed requirement. A uniform +1 °C then shifts bloom by

  S = −(D − t0) / (T(D) − Tb) days per °C.

As bloom moves earlier, (D − t0) shrinks, which weakens S, and T(D) falls, which strengthens S. So the heat-sum expectation can go either way, and this test can fail.

**Computation:**
- Same panel, groups and 14 five-year pieces as H68; first and full bloom.
- For each station and piece:
  - D̄ = mean bloom DOY in the piece;
  - T(·) = the piece's mean daily temperature curve from 1 Feb to 31 May, smoothed with a 15-day running mean;
  - t0 = 1 Feb, Tb = 5 °C (the same as the H61 heat sum).
- S_pred for a group and piece is the average over its stations, weighted as in H68 (the station's within-piece F variance).
- Station-piece cells with T(D̄) − Tb < 1 °C are excluded as unstable.

**Tests (2,000 station-cluster bootstraps, seed 20261213):**
- **P1:** the trend of S_pred across pieces per group, in days/°C per decade. Compared with the H68 observed trend.
- **P2:** within each group (group-demeaned), the correlation across pieces between observed β (H68) and S_pred.
- **P3, decomposition:** S_pred recomputed with
  - (i) bloom date fixed at the station's full-period mean, so only the temperature curve changes;
  - (ii) the temperature curve fixed at the full-period mean, so only bloom timing changes.

**Decision rule:**
- **"Heat-sum logic explains the strengthening"** needs all three:
  1. the P1 trend is negative with its CI excluding 0 in all three groups, for both stages;
  2. the pooled-group P1 trend is at least half the observed trend;
  3. the P2 correlation is > 0 with its CI excluding 0.
- **"Partly"** if condition 1 holds but 2 or 3 fails.
- **"Not explained"** if the P1 trend is ≥ 0 or its CI includes 0 in most groups.

**Checks:** Tb = 3 °C; t0 = 1 Jan.

**Limits:** this is a first-order formula. It ignores chilling, photoperiod, and daily variation around the mean curve.

**Script:** `scripts/sensitivity_heatsum.py`.

**Results (2026-12-10): heat-sum logic does not explain the strengthening ("not explained" under the declared rule).**

Trend per decade (days/°C), primary settings. In this table, observed β trends are plain OLS across pieces, to match the S_pred trends, so they differ slightly from the WLS values in H68.

| | Observed | Heat-sum expectation | from warmer curve only | from earlier bloom only |
|---|---|---|---|---|
| First, warm | −0.21 [−0.34, −0.04] | +0.33 [0.20, 0.44] | +0.32 | −0.03 |
| First, cold | −0.18 [−0.26, −0.11] | −0.05 [−0.23, 0.13] | +0.26 | −0.62 |
| First, average of groups | −0.14 [−0.19, −0.08] | +0.19 [0.11, 0.27] | +0.36 | −0.33 |
| Full, warm | −0.00 [−0.11, 0.11] | +0.18 [0.12, 0.24] | +0.20 | −0.07 |
| Full, cold | −0.19 [−0.25, −0.13] | −0.10 [−0.26, 0.07] | +0.21 | −0.46 |
| Full, average of groups | −0.07 [−0.11, −0.02] | +0.12 [0.06, 0.18] | +0.26 | −0.21 |

- **P1 fails:** the expectation is weakening in the warm and middle groups, and near zero at cold stations.
- **P2 fails:** the piece-to-piece correlation between observed β and S_pred is −0.12 [−0.23, 0.04] for first bloom and −0.01 [−0.15, 0.14] for full.
- **Checks agree:** Tb = 3 °C and t0 = 1 Jan give the same signs.

**Decomposition:**
- Earlier bloom on its own does push towards stronger sensitivity, because bloom now falls in cooler days, closer to the base temperature. That effect is largest at cold stations.
- But the spring temperature curve itself warmed, which pushes the other way by more, so the formula's net expectation is weakening.
- The formula's absolute sensitivities (−6 to −18 days/°C) are also 2–4 times the observed −3 to −4. A fixed-requirement heat sum from 1 Feb is too crude a description.

**Conclusion:** the observed strengthening is real (H68), but it is not what a fixed heat sum predicts. Candidates left untested:
- a forcing requirement that falls as chilling changes;
- photoperiod;
- the F window capturing a different part of spring as bloom moves.

**Files:**
- scripts: `scripts/sensitivity_heatsum.py`, `scripts/plot_sensitivity_heatsum.py`;
- data: `data/sensitivity_heatsum_{pieces,tests}.csv`;
- figure: `plots/window_sensitivity/sensitivity_heatsum.png`.

`report.tex` is unchanged.

### H70: Does a chill-dependent warmth requirement explain the stronger spring response? — declared 2026-12-10

**Question:** H68 found that bloom's response to spring temperature strengthened by about 0.1–0.2 days/°C per decade in every group. H69 showed that a fixed heat requirement predicts the opposite. A standard idea in phenology is that the warmth a tree needs falls when it has had more winter chilling. Winter chilling has declined, so the requirement may have risen. Does a heat-sum model with a chill-dependent requirement reproduce the observed strengthening?

**Data:** the H62/H68 panel (81 Somei-yoshino stations; first and full bloom).
- CD = Nov–Feb days with a daily mean of 0–7.2 °C (as in the pilot).
- G = the heat sum from 1 Feb to bloom, Σ max(0, T − 5 °C).

**Models (fitted on all seasons, per station group: warm/middle/cold):**
- **Fixed:** requirement R = station mean G.
- **Chill:** R = a_station + g·CD. Here g is pooled within the group, with station intercepts.
- For each model and season, the emulated bloom date is the first day from 1 Feb on which the season's actual cumulative heat sum reaches R.

**Tests (2,000 station-cluster bootstraps that refit g and re-emulate; seed 20261214):**
- **C1:** g < 0 (more chill, less warmth needed). Per group and pooled.
- **C2:** CD declined over 1953–2022, per group (trend per decade).
- **C3 (primary):** run the H68 analysis unchanged on the emulated dates: 5-year pieces, pooled regression on F with station intercepts, WLS trend across pieces. Compare the result with the observed H68 trend, using the average over the three groups.
- **C4:** chill-model trend minus fixed-model trend.

**Decision rule (each stage separately; the verdict needs both):**
- **"Chilling explains the strengthening":**
  1. the pooled g CI excludes 0 (negative);
  2. the chill-model emulated trend is negative with its CI excluding 0, and at least half the observed trend;
  3. the C4 difference is negative with its CI excluding 0.
- **"Partly":** 1 holds and the chill-model trend is negative with its CI excluding 0, but 2 or 3 fails.
- **"Not explained":** otherwise.

**Limits:**
- Models are fitted in-sample.
- CD uses daily means, not hourly chill.
- Emulated dates take only the heat sum into account, not photoperiod.

**Script:** `scripts/sensitivity_chill.py`.

**Results (2026-12-10): "not explained" in both stages under the declared rule. Chilling does matter for the requirement, and it removes the weakening that a fixed heat sum predicts for full bloom, but it does not produce the observed strengthening.**

**C1, the requirement falls with chilling:**
- The pooled slope is −1.41 [−1.54, −1.30] °C·days of heat sum per chill day for first bloom, and −1.84 [−1.99, −1.69] for full.
- It is steepest at warm stations (−2.4 / −3.2) and weak at cold stations (−0.3).
- The chill-dependent requirement fits bloom dates better in-sample: RMSE 3.45 / 3.41 days, against 4.41 / 4.47 for a fixed requirement.

**C2, chill days changed:**
- They fell at warm stations (−2.6 / −2.7 days per decade) and middle stations (−1.3).
- They **rose** at cold stations (+1.2). Warming moves cold-station winter days up into the 0–7.2 °C band.

**C3/C4, the H68 analysis run on emulated dates.** Trend in days/°C per decade; the observed values reproduce H68 exactly.

| | Observed | Fixed requirement | Chill requirement |
|---|---|---|---|
| First, average of groups | −0.18 [−0.23, −0.13] | +0.02 [−0.02, 0.06] | +0.01 [−0.04, 0.05] |
| Full, average of groups | −0.15 [−0.19, −0.10] | +0.09 [0.04, 0.13] | −0.04 [−0.08, 0.00] |
| Full, warm | −0.13 | +0.21 [0.11, 0.30] | −0.04 [−0.13, 0.07] |
| Full, middle | −0.10 | +0.13 | −0.02 |
| Full, cold | −0.21 | −0.08 | −0.05 |

- **Chill minus fixed:** −0.01 [−0.05, 0.03] for first bloom; **−0.12 [−0.16, −0.09]** for full bloom.

**Interpretation:**
- **Full bloom:** a chill-dependent requirement turns the fixed model's predicted weakening into roughly no change, mostly at warm and middle stations. This matches H68, where the warm-station full-bloom trend vanished once winter terms were added. But neither model reproduces the strengthening of about −0.15 days/°C per decade. That remains unexplained.
- **First bloom:** chilling makes no difference to the trend.
- **Size:** both heat-sum models also overstate the level of sensitivity (−3.9 to −5.6 days/°C, against the observed −3.0 to −3.8).
- **Still untested:** photoperiod; a heat sum with a different base or a nonlinear temperature response; changes in observation practice.

**Files:**
- scripts: `scripts/sensitivity_chill.py`, `scripts/plot_sensitivity_chill.py`;
- data: `data/sensitivity_chill_{tests,pieces}.csv`;
- figure: `plots/window_sensitivity/sensitivity_chill.png`.

`report.tex` is unchanged.

### H71: Day length, temperature-response shape, and measurement as explanations for the stronger spring response — declared 2026-12-10

**Question:** H68 found that bloom's response to spring temperature strengthened (about −0.15 to −0.18 days/°C per decade, averaged over groups). A fixed heat sum (H69) and a chill-dependent heat sum (H70) do not reproduce this. We test three remaining explanations on the same panel and 5-year pieces.

**A. Day length.**
- Development accrues as photothermal units, max(0, T − 5 °C) × L/12, where L is the day length in hours from the station latitude and date (Forsythe et al. 1995 formula).
- Requirement: a_station + g·CD, with g pooled per group as in H70. A variant without the chill term is also run.
- Bloom dates are emulated and put through the H68 analysis unchanged.

**B. Shape of the temperature response.** Same emulation, with the chill-dependent requirement:
- **B1:** a sigmoid rate, 28.4 / (1 + exp(−0.185 (T − 18.4))) (the UniForc forcing curve);
- **B2:** a linear rate with base 0 °C.

**C. Measurement and records.** The observed H68 trend recomputed:
- **C1:** dropping every station-piece in which a temperature homogeneity break or relocation falls (the H62 break list);
- **C2:** instrumenting each station's F by the mean F of the other stations in its group in the same season. This removes the attenuation that local measurement noise causes;
- **C3:** the trend in within-piece variance of F. If F varies more within recent pieces, a fixed measurement error attenuates β less.

Bloom-observation practice (specimen-tree changes, observer criteria) has no record in our data. It is not tested, and the report will say so.

**Inference:** 2,000 station-cluster bootstraps (seed 20261215). Trends are averaged over the three groups, as in H70.

**Decision rules (each needs both stages):**
- **A, B:** "explains" if the emulated trend is negative with its CI excluding 0, and at least half the observed trend. "Partly" if it is negative with its CI excluding 0 in at least one stage. Otherwise "not explained".
- **C:** "not a measurement artefact" if the C1 and C2 trends are both negative with CIs excluding 0. "Measurement contributes" if the C2 trend is less than half the observed one.

**Script:** `scripts/sensitivity_remaining.py`.

**Results (2026-12-10).** Trend in days/°C per decade, average of the three groups, first / full bloom. The observed trend is −0.18 [−0.23, −0.13] / −0.15 [−0.19, −0.10].

**A. Day length: not explained.**
- With the chill requirement: +0.01 [−0.03, 0.05] / −0.03 [−0.07, 0.01].
- Without the chill term: +0.01 / +0.07 [0.03, 0.11], weakening like the fixed heat sum.
- Day length barely changes the chill-model result.

**B. Shape of the temperature response:**
- **B1, sigmoid: "partly"** under the rule. It is −0.03 [−0.07, 0.01] / −0.05 [−0.09, −0.02]. Full bloom is negative with its CI excluding 0, but only about a third of the observed trend. It is the closest of the models, but still far short.
- **B2, base 0 °C: not explained.** It is +0.02 / −0.03, with both CIs including 0.

**C. Measurement and records: not a measurement artefact.**
- **C1:** pieces with a temperature-record break hold 2.2% of station-seasons. Without them the trend is −0.18 [−0.23, −0.13] / −0.15 [−0.19, −0.11], unchanged.
- **C2:** with F taken from neighbouring stations (instrumented), the trend is −0.21 [−0.27, −0.16] / −0.19 [−0.24, −0.13]. That is slightly stronger, not weaker, so local measurement noise is not producing the strengthening.
- **C3:** the within-piece variance of F *fell* (−0.08 / −0.04 °C² per decade). With fixed noise this would weaken the OLS response, which is the opposite direction. So it cannot produce the strengthening either.

**Overall:**
- The strengthening is robust to temperature-record breaks and to measurement noise in temperature.
- None of the heat-sum variants tested reproduces it: fixed requirement, chill-dependent, day length, sigmoid, base 0 °C. Each gets 0–35% of the observed trend at best.
- What remains untested is bloom-side observation practice (specimen-tree replacement, ageing trees, observer criteria). There is no record of it in our data.
- Another possibility is a response to something not in these models, for example temperature variability within the forcing window, or rising CO₂. These are open.

**Files:**
- scripts: `scripts/sensitivity_remaining.py`, `scripts/plot_sensitivity_remaining.py`;
- data: `data/sensitivity_remaining_tests.csv`;
- figure: `plots/window_sensitivity/sensitivity_explanations.png`.

`report.tex` is unchanged.

---

### Repository trim — 2026-12-10

This is a housekeeping note, not a hypothesis.

**Removed** (still in commit 30cbf46):
- the `archive/` folder;
- the Open-Meteo weather comparison;
- the temperature-distribution and JMA-extremes screens (H36–H41);
- the Kyoto transition models (H43);
- the derivative-free return maps, the window-boundary bootstraps;
- seven plots in no report.

**Moved out of the archive**, because the final report needs them:
- Scripts, to `scripts/`: `kyoto_master_analysis.py`, `roadmap_week1_validation.py`, `jma_deep_checks.py`, `jma_degree_day_model.py`, `station_physical_analysis.py`, `station_moving_equilibrium.py`, `fit_daily_thermal_response.py`.
- Their 19 result files, to `data/`.

Paths in earlier entries that start with `archive/scripts/` or `archive/data/` now start with `scripts/` or `data/`. The files are unchanged.

**Restored from the session logs** (code that had been run only as one-off commands):
- `scripts/paper_nld_tanh_holdout.py` (H46)
- `scripts/build_species_audit.py`
- `scripts/build_station_move_events.py` (H48, H51)
- `scripts/fetch_jma_seasonal_extension.sh`

Each was rerun against the committed inputs. The outputs match the committed files byte for byte, apart from the species audit's page download and the seasonal download, which were not rerun.

The full list of what was kept and removed is in `docs/paper_inventory.md`.
