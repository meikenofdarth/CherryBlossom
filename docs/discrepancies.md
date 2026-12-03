# Week 1 audit: findings and discrepancies

**Date:** 2026-11-04  
**Scope:** existing repository files only. No new data were fetched and no analysis script was created or changed. The adopted Kyoto OLS was reproduced once from its existing JMA station-year table to verify the published equation; other checks below use saved outputs.

## 1. Earlier thermal-model gain versus later matched comparison

The report's **2.48 versus 3.59 days** result is not a like-for-like estimate of the later 20-station model comparison. H34's score file and validation script show:

- The early result comes from an **eight-station** set with enough seasonal JMA daily coverage, **first bloom only**, and three expanding windows. There are 23 available station/fold comparisons. Median chronological RMSE is 2.48 days for forcing-only and 3.59 for a station-specific February–March regression. In leave-one-station-out transfer, the forcing model is 9.08 days versus 7.14 for pooled temperature plus latitude.
- In `shared_two_threshold_scores.csv`, the later comparison covers **up to 20 stations**, scores first and full bloom separately across three chronological windows, and pairs each process law with a station-specific February–March linear fit on the same test folds. Median first/full RMSE is 5.99/6.01 days for calibrated degree-days, 4.79/4.86 for Q10, 5.05/4.93 for sigmoid, and 5.44/5.16 for the learned spline; the matched linear scores are 3.41/3.83 days. LOSO Q10 is 5.45/5.68 versus 4.46/4.90 for pooled temperature plus latitude.
- The training objectives also differ. H34 chooses base temperature, forcing threshold, and chill-day threshold to minimize **training bloom-date RMSE**. The later response-law fit chooses the shared rate curve and start by minimizing **within-station accumulated-exposure inconsistency**, then calibrates station/stage thresholds. That objective does not directly optimize held-out date prediction.

These results are consistent: the small H34 pilot found a within-station chronological gain for one target and selected station set, while the broader shared-law study did not show that the response laws transfer or beat matched linear baselines. `reportNew.tex` labels 2.48/3.59 as the earlier eight-station first-bloom pilot and places it in the appendix. Use the later matched table for the headline model comparison. No rerun is needed.

**Sources:** `data/jma_chill_forcing_validation_scores.csv`, `data/thermal_models_both_stages_scores.csv`, `data/shared_two_threshold_scores.csv`, `data/daily_thermal_baseline_scores.csv`; `scripts/validate_chill_forcing_models.py`, `scripts/fit_shared_two_threshold_model.py`, `scripts/fit_daily_thermal_response.py`; H34 and the completed shared-law comparison in `research_roadmap.md`.

## 2. Existing-file checks closed

### Aono/JMA overlap

`data/kyoto_aono_jma_overlap.csv` has **58 shared nonmissing years (1953–2010)** and **13 exact normalized-DOY matches**. Treat the series as overlapping records with unresolved source/definition differences, not independent confirmation. This resolves the open overlap count without making a new data fetch.

### March versus February–March

The saved nested-window table has **47 outer test years (1978–2024)**. March was selected in every outer fold. Recomputed RMSE from the saved predictions is **2.524 days for March** and **3.002 days for February–March**. The adopted Kyoto equation has also been reproduced from the existing 72-row JMA weather join: intercept 119.5477, slope −2.8777 days/°C, slope 95% CI [−3.3051, −2.4503], R² 0.7204. This confirms the rounded equation in the status file and report. It supports March among the tested windows, not as a universal biological optimum.

### “Not stated” species label

JMA's [Biological Seasonal Observation Guidelines](https://www.data.jma.go.jp/sakura/data/shishin.pdf) name Somei-yoshino as the standard cherry observation target and permit substitute species in regions where it does not grow. The guidance does **not** identify the species for every station and historical year in the supplied table. Keep “Not stated” as a Yoshino-group working assumption, and describe named regional and station-history exceptions. Do not promote the assumption to a verified taxonomic fact. The current JMA [phenological observation page](https://www.data.jma.go.jp/sakura/data/) links the guidance and official records.

## 3. Path and draft-content drift — resolved for the active draft

- `reportNew.tex` remains the active report. Its `images/...` paths are intentional in the user's Overleaf project and are preserved. All 27 active image references were mapped to existing local `plots/...` assets; local TeX compilation is not available in this environment.
- `dynamical_analysis_report_v2.tex` is source material only, not an alternate final report.
- The active draft now has a complete abstract and data/study-design section, a dedicated geographic section, explicit methods/validation descriptions, H44 in the main text, supplementary H34 and dynamics figures. A bibliography section is currently omitted at the user’s request; source attributions remain in the text. Obsolete commented report sections were removed after their relevant content was incorporated into live prose.
- The prior spline medians in the claims ledger were reconciled with `shared_two_threshold_scores.csv`: chronological monotone-spline medians are 5.44/5.16 days (first/full). The broader 90-station histogram is now distinguished from the 73-station common-window analysis.
- The previous arbitrary figure/table cap has been removed from the report brief and plan. No figure count is imposed; usefulness, verification, legibility, and redundancy guide selection.
- The active `next_chat_handoff.md` retains older workflow language. (The former `FINAL_REPORT_BRIEF.md` and `FINAL_REPORT_PLAN.md` were deleted on 2026-12-03; `PROJECT_STATUS.md` is now the reference.)

## 4. Inventory outputs with no research-log filename entry

A basename scan found **68 of 112** distinct CSV/TXT/log names listed in `data_inventory.md` that do not appear anywhere in `research_log.md`. This includes source/coverage files, archived legacy files, intermediate tables, and newer outputs; absence of a filename in the log does not mean its analysis is missing or invalid. Week 4 should reconcile only retained outputs that the final report cites, using the claims ledger. Do not add 68 speculative hypothesis entries.

- `daily_thermal_baseline_predictions.csv`
- `daily_thermal_baseline_scores.csv`
- `daily_thermal_response_curves.csv`
- `daily_thermal_response_predictions.csv`
- `daily_thermal_response_scores.csv`
- `derivative_free_dependence.csv`
- `derivative_free_return_maps.csv`
- `duration_latitude_block_bootstrap.csv`
- `duration_regional_model.csv`
- `duration_thermal_oof_slopes.csv`
- `geographic_spatial_block_bootstrap.csv`
- `geographic_station_trends_hac.csv`
- `geographic_trend_uncertainty.csv`
- `jma_daily_extremes.csv`
- `jma_daily_kyoto_pilot.csv`
- `jma_daily_nov_may_available.csv`
- `jma_daily_nov_may_coverage.csv`
- `jma_daily_observed.csv`
- `jma_daily_station_ids.csv`
- `jma_daily_streaming_failures.csv`
- `jma_hourly_kagoshima_2022_23.csv`
- `jma_hourly_kyoto_2022_23.csv`
- `jma_hourly_kyoto_pilot.csv`
- `jma_rolling_origin_predictions.csv`
- `jma_rolling_origin_scores.csv`
- `kyoto_aono_jma_overlap.csv`
- `kyoto_aono_rolling_cv.csv`
- `kyoto_cleaned.csv`
- `kyoto_jma_nested_window_cv.csv`
- `kyoto_temperature_robustness.csv`
- `limit_cycle_power.csv`
- `limit_cycle_power_summary.csv`
- `network_common_mode_bootstrap.csv`
- `network_common_mode_loadings.csv`
- `network_common_mode_scores.csv`
- `network_common_mode_summary.csv`
- `oof_duration_response_check.csv`
- `openmeteo_daily_nov_may.csv`
- `shared_duration_window_mechanism.csv`
- `shared_kernel_stability.csv`
- `shared_kernel_stability_daily.csv`
- `shared_q10_refit_bootstrap.csv`
- `shared_threshold_calibration_curve.csv`
- `shared_threshold_calibration_summary.csv`
- `shared_two_threshold_curves.csv`
- `shared_two_threshold_order_check.csv`
- `shared_two_threshold_predictions.csv`
- `shared_two_threshold_scores.csv`
- `shared_two_threshold_sensitivity_kernels.csv`
- `station_duration_slope_latitude.csv`
- `station_seasonal_window_panel.csv`
- `station_seasonal_window_robustness.csv`
- `station_seasonal_window_robustness_panel.csv`
- `station_seasonal_window_slopes.csv`
- `station_trends.csv`
- `station_year_weather_validation.txt`
- `surrogate_loop_calibration.csv`
- `temp_distribution_features.csv`
- `thermal_models_both_stages_predictions.csv`
- `thermal_models_both_stages_scores.csv`
- `thermal_sensitivity_kernels.csv`
- `thermal_station_calibration_scores.csv`
- `thermal_station_calibration_summary.csv`
- `weather_source_daily_validation.csv`
- `weather_source_monthly_validation.csv`
- `window_boundary_bootstrap.csv`
- `window_boundary_bootstrap_replicates.csv`
- `window_mechanism_block_bootstrap.csv`

## 5. Report decisions for the editorial pass

- Main narrative: Aono Kyoto change; observed-temperature association and the JMA Kyoto equation; broad station advance and regional/window-dependent duration; a compact matched model comparison; limits of dynamical claims.
- Put the eight-station H34 thermal gain and detailed phase-path work in an exploratory appendix. Use the later matched 20-station process-law comparison when describing out-of-sample performance.
- Per the hourly addendum, promote H44 to one short main-text subsection and one table. Do not fit a chill threshold to the three hourly seasons.
- Tier 1–2 remain gated on the user's Kyoto downloads, at least 25 qualifying seasons, checks and deadlines. The report must be complete without those tiers.


## 6. Report figure and score verification (2026-11-04)

- Reviewed the report's principal map, Kyoto trend and temperature plots, latitude panels, matched RMSE plot, recurrence plots, shared-response curve, and duration out-of-fold slope panel against their local assets and lineage entries. Overleaf `images/...` paths are intentional per the user; the local `plots/...` counterparts are recorded in `plot_lineage.md`.
- Found that `histogram_full_trends.png` is generated from 90 stations with at least 15 dates (80 `Not stated`, 10 Sargent-labelled after exclusions), not the 73-station 1961--2010 common-window sample. It was removed from the common-window result slot and retained in the appendix with the actual sample described.
- Recomputed the four matched score medians from `shared_two_threshold_scores.csv`. The monotone spline chronological medians are 5.44/5.16 days (first/full); the claims ledger's former 5.23/5.18 values were stale and have been corrected.
- Reviewed `geographic_trend_bootstrap.png`: its full-bloom trend block interval crosses zero, whereas the duration trend interval is negative. The report caption now states this distinction.
- Verified bibliographic metadata for Aono and Kazui (2008), Sunny et al. (2023), and Linvill (1990) against the publication records/PDFs; JMA tool and guideline URLs are official JMA pages. The modern station CSVs have incomplete upstream release metadata, which is disclosed in the report rather than assigned an invented citation.
