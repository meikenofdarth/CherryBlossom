# Plot lineage inventory

**Reviewed:** 2026-11-12  
**Scope:** the retained plot selection and current report’s 27 active image instances, including grouped four-station appendix plates. The report may include any number of figures that add verified, nonredundant evidence; remaining candidates are assessed for usefulness and readability rather than a fixed count. The current appendix includes four-station period-scan, recurrence, and held-out prediction plates. Plots are grouped only when the same script and input sources generate the whole set. “Primary source” means the observational data ultimately used; where a plot consumes a derived result table, that intermediate is also named.

## Report usage and known path issue

`reportNew.tex` is the active report and `dynamical_analysis_report_v2.tex` is source material only. The user confirms that `images/...` figure paths are intentional for their Overleaf project; those references are preserved. This inventory maps each report image to its local `plots/` asset and producer. Local TeX compilation remains unavailable in this workspace, so Overleaf compilation is still the final layout check.

## Individual and small plot sets

| Plot path(s) | Producing script | Source data / upstream result | Role / note |
|---|---|---|---|
| `plots/step1_doy_vs_year.png`, `archive/plots/step1_doy_distribution.png` | `scripts/step1_clean_explore.py` | `data/kyoto2010flower.txt`; `data/kyoto2010temp.txt` is also loaded for the companion analysis context | Historical Kyoto exploratory plots; temperature reconstruction is not independent of bloom. Not selected for main text. |
| `archive/plots/step2_doy_vs_temp.png`; `step2_temp_residuals.png` is not present in the current tree | `archive/scripts/step2_baseline_regressions.py` | `data/kyoto_cleaned.csv`, derived from the Kyoto source files | Legacy mixed/reconstructed-temperature comparisons; do not use as observed-temperature evidence. |
| `plots/kyoto_observed_doy_vs_temperature.png`, `plots/residuals_vs_year_observed.png`, `plots/doy_trends_split.png` | `scripts/kyoto_corrected_analysis.py` | `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt`; observed-temperature figure uses years with instrumental temperature | Corrected Kyoto observational analysis. `doy_trends_split.png` is selected as F2; the 30-year rolling mean interpolates gaps and 1850 is a descriptive split, not an estimated breakpoint. |
| `plots/histogram_full_trends.png` | `scripts/jma_trend_histogram.py` | JMA/Kaggle first- and full-bloom wide tables under `data/JMA-kaggle_dataest/` | Supplementary only: 90 stations with ≥15 dates after exclusions (80 “Not stated”, 10 Sargent-labelled), not the 73-station 1961–2010 common-window sample. The plot title overstates “Yoshino” certainty; the report caption clarifies the unresolved labels. |
| `plots/latitude_regressions.png` | `scripts/jma_latitude_analysis.py` | JMA/Kaggle first/full bloom tables plus `station_coords_template.csv` | Selected as F5 for station-level latitude patterns; eligible sample is 73 “Not stated” stations, and duration-temperature seasonal-window estimates are summarized from separate saved CSVs. |
| `plots/jma_weather_station_map.png` | `scripts/jma_latitude_analysis.py` | `data/jma_daily_station_ids.csv` joined to `data/JMA-kaggle_dataest/station_coords_template.csv` | Longitude/latitude station-location scatter for the 20 JMA weather stations; no coastline basemap. |
| `plots/temperature_sensitivity.png` | `scripts/jma_temperature_sensitivity.py` | `data/station_year_weather.csv` or `data/station_year_weather_jma.csv`, selected by `WEATHER_FILE` environment variable | Weather-source version must be recorded when regenerating; the PNG alone does not reveal which environment was used. |
| `plots/kyoto_jma_march_fit.png` | `scripts/jma_temperature_sensitivity.py` with `WEATHER_FILE=data/station_year_weather_jma.csv` | `data/station_year_weather_jma.csv`; nested RMSE from `archive/data/kyoto_jma_nested_window_cv.csv` | Kyoto JMA fit, n=72: slope −2.88 days/°C (95% CI −3.31 to −2.45), R²=0.72; saved nested March holdout RMSE 2.52 days across 47 years. Shading is the 95% mean-fit confidence interval. |
| `archive/plots/station_temperature_slope_latitude.png`, `archive/plots/station_phase_space_selected.png` | `archive/scripts/station_physical_analysis.py` | `station_year_phenology.csv`, `station_year_weather.csv`, and station coordinates; set `WEATHER_FILE=data/station_year_weather.csv` | Legacy/Open-Meteo run. |
| `archive/plots/station_temperature_slope_latitude_jma.png`, `archive/plots/station_phase_space_selected_jma.png` | `archive/scripts/station_physical_analysis.py` | `station_year_phenology.csv`, `station_year_weather_jma.csv`, and station coordinates; set `WEATHER_FILE=data/station_year_weather_jma.csv` | Preferred JMA run. |
| `archive/plots/station_moving_equilibrium.png` | `archive/scripts/station_moving_equilibrium.py` | `station_year_phenology.csv` and `station_year_weather.csv` | Open-Meteo weather version. |
| `archive/plots/station_moving_equilibrium_jma.png` | `archive/scripts/station_moving_equilibrium.py` | `station_year_phenology.csv` and `station_year_weather_jma.csv` | JMA weather version. |
| `archive/plots/step4_physical_equation.png` | `archive/scripts/step4_physical_equation.py` | JMA/Kaggle Kyoto full-bloom dates; the script fetches Open-Meteo Archive daily mean temperature at runtime rather than reading a retained local weather file | Legacy fixed 400-degree rule; not the preferred JMA result, and rerunning performs a network request. |
| `archive/plots/aikawa_trend.png`, `archive/plots/sparse_trend.png` | **Unresolved:** no current script contains a matching output path/save call | Likely JMA/Kaggle phenology tables; exact inputs and generation version not recoverable from the image alone | Mentioned in older log/summary; archived because neither current report uses it, but provenance remains unresolved. |
| `archive/plots/Phase2_Theoretical/Phase2_Theoretical_Fit_Aono.png` | `archive/scripts/phase2_theoretical_fit.py` | `data/kyoto_cleaned.csv` | Exploratory Aono curve fit. |
| `archive/plots/Aono_Kyoto/Aono_Kyoto_Advanced_Dynamics.png` | `archive/scripts/advanced_dynamics_aono.py` | `data/kyoto_cleaned.csv` | Exploratory Aono phase-space plot. |
| `plots/derivative_free_return_maps.png` | `scripts/derivative_free_phase_analysis.py` | `data/station_year_weather_jma.csv` | JMA-adjusted station return maps. |
| `plots/climate_adjusted_recurrence_summary.png` | `scripts/climate_adjusted_recurrence_test.py` | `data/station_year_weather_jma.csv`; image summarizes generated `data/climate_adjusted_recurrence_test.csv` | Exploratory recurrence test; no climate-adjusted period survived multiplicity correction. |
| `plots/geographic_trend_bootstrap.png` | `scripts/geographic_trend_uncertainty.py` | `data/station_year_phenology.csv`; summarizes geographic bootstrap outputs | Geographic trend uncertainty. |
| `plots/network_common_modes.png` | `scripts/network_common_modes.py` | `data/station_year_phenology.csv` and `data/station_year_weather_jma.csv` | Common station anomaly modes and climate comparison. |
| `plots/duration_thermal_oof_slopes.png` | `scripts/duration_regional_sensitivity.py` | `station_year_weather_jma.csv` plus `thermal_models_both_stages_predictions.csv` | Predicted versus observed held-out duration-temperature slopes. |
| `plots/jma_chill_forcing_candidates.png` | `scripts/jma_chill_forcing_candidates.py` | `station_year_phenology.csv`, `jma_daily_observed_streaming.csv`, and `jma_daily_seasonal_extension.csv` | Exploratory daily-mean proxy candidates. |
| `plots/jma_chill_forcing_validation.png` | `scripts/validate_chill_forcing_models.py` | Inputs inherited from `jma_chill_forcing_candidates.py`: phenology and JMA daily mean/seasonal extension; plot summarizes `jma_chill_forcing_validation_scores.csv` | Chronological and station holdouts; daily-mean chill proxy, not observed chill hours. |
| `archive/plots/daily_thermal_response_curves.png` | `archive/scripts/plot_daily_thermal_response.py` | `archive/data/daily_thermal_response_curves.csv`; upstream fits use JMA station-year phenology/weather | Candidate response-law curves. |
| `plots/shared_two_threshold_response.png` | `scripts/plot_shared_two_threshold_response.py` | `data/shared_two_threshold_curves.csv`; upstream fit uses station-year phenology and JMA weather | Shared response law; exploratory, does not beat baseline reliably. |
| `plots/matched_model_rmse.png` | `scripts/plot_shared_two_threshold_response.py` | `data/shared_two_threshold_scores.csv` | Selected as F6. Four panels summarize median held-out RMSE across station/fold score rows from 20 stations, separating chronology and leave-one-station-out. Baseline: station-specific Feb–Mar for chronology; pooled Feb–Mar plus latitude for LOSO. |
| F7 composite (in `reportNew.tex`) | LaTeX subfigures and a compact score strip; no new plot-generation script | `plots/phase_space_smoothing_sensitivity/kyoto_sensitivity.png`; `.../wakkanai_sensitivity.png`; `plots/climate_adjusted_recurrence_summary.png`; `archive/data/recurrence_model_holdout_scores.csv` | Smoothing sensitivity, 40 climate-adjusted period scans (none Holm-significant), and periodic-term holdout result (periodic model better in 1/8 station-stage pairs; median 4.82 vs 4.20 days). Keep panel-specific samples clear. |
| F8 investigation map (in `reportNew.tex`) | Report-native framed LaTeX minipage diagram; no input image | `docs/claims_ledger.csv` and report decisions | Four-question synthesis: Kyoto historical change → station network/geography → temperature and process-model comparisons → dynamical-systems evidence threshold. Not a new empirical result. |

## Multi-image families

| Exact image set | Producing script | Source data / upstream results | Role / note |
|---|---|---|---|
| Retained: `plots/JMA-102_cities_plots/advanced_dynamics/001_Wakkanai_advanced.png` and `066_Kyoto_advanced.png`. Archived: the other 99 station files in `archive/plots/JMA-102_cities_plots/advanced_dynamics/` (station 092 has no image). | `scripts/advanced_dynamics_102.py` | `data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv`, `sakura_full_bloom_dates.csv` | The two retained examples are referenced in the report drafts; other station portraits are exploratory. |
| Retained: `plots/expanded_phase_space_audit/wakkanai_phase_audit.png`. Archived: the other 51 station files in `archive/plots/expanded_phase_space_audit/`. | `scripts/expanded_phase_space_audit.py` | The two JMA/Kaggle station bloom tables plus `data/advanced_dynamics_station_audit.csv` for station coverage | Wakkanai is referenced in the report; the rest are retained in the archive. |
| `plots/phase_space_smoothing_sensitivity/{kyoto,wakkanai,kagoshima,osaka}_sensitivity.png` | `scripts/phase_space_smoothing_sensitivity.py` | JMA/Kaggle first- and full-bloom station tables | Descriptive smoothing sensitivity; not evidence of cycles. |
| `plots/phase_space_oscillation_screen/{kyoto,wakkanai,kagoshima,osaka}_trend_period_screen.png` | `scripts/phase_space_oscillation_screen.py` | JMA/Kaggle first- and full-bloom station tables | Detrending-sensitive exploratory period screen. |
| `plots/phase_space_recurrence_audit/{kyoto,wakkanai,kagoshima,osaka}_recurrence.png` | `scripts/phase_space_recurrence_audit.py` | JMA/Kaggle first/full bloom tables plus `data/station_year_weather_jma.csv` | Exploratory recurrence diagnostics. |
| `plots/recurrence_model_holdout/{kyoto,wakkanai,kagoshima,osaka}_heldout_predictions.png` | `scripts/validate_recurrence_models.py` | `data/station_year_weather_jma.csv` | Held-out temperature/periodic model comparisons. |

## Reference images with no in-repository producer

These archived files are references, not outputs of a current project plotting script:

- `archive/plots/teammate_reference/001_Wakkanai_smoothed.png`
- `archive/plots/teammate_reference/Aono_Kyoto_PhaseSpace_3D.png`
- `archive/plots/teammate_reference/Aono_Kyoto_dx2dt_vs_x2.png`
- `archive/plots/teammate_reference/Aono_Kyoto_smoothed.png`

No exact generating script or input data is retained. Preserve their supplied-reference status in any report; do not cite them as reproducible project outputs.

## Archive decision

The 169 images not referenced by either current report draft have been moved, not deleted. This includes the old mixed/reconstructed-temperature plot, the fixed 400-degree illustration, unreferenced model-response charts, unused station portrait panels, and reference-only images. `archive/docs/ARCHIVE_INDEX.md` records the file groups. The 32 retained plot files are candidate report images, including some exploratory figures that the report may still omit.

Two moved figures, `archive/plots/aikawa_trend.png` and `archive/plots/sparse_trend.png`, still lack a recoverable producer and exact input record; they were archived because neither report uses them. Their lineage remains unresolved.

Some scripts regenerate candidate report images, but the TeX drafts still prepend a nonexistent `images/` directory to many paths. Repair and compile the chosen report before removing any of the 32 retained candidates. Some scripts fetch external weather on rerun; consult this map and the script before execution.

## Phase-wise parameter figures (report §8, added 2026-12-03)

All four are produced by `scripts/plot_piecewise_results.py` into `plots/piecewise/`; upload them to Overleaf `images/`.

| Plot | Source data / upstream result | Role |
|---|---|---|
| `plots/piecewise/kyoto_phase_ramps.png` | `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt` (refit with H55 functions); `data/kyoto_piecewise_phase_model_scores.csv` | Fig. 7, Kyoto phase-wise slope and held-out RMSE |
| `plots/piecewise/tanh_station_holdout.png` | `data/paper_nld_tanh_holdout_scores.csv`, `data/station_year_phenology.csv` | Fig. 8, tanh vs linear trend (H46) |
| `plots/piecewise/sigmoid_temperature_holdout.png` | `data/species_piecewise_temperature_scores.csv` | Fig. 9, H57 median RMSE |
| `plots/piecewise/loso_phase_ramp.png` | `data/loso_species_phase_ramp_scores.csv` | Fig. 10, H58 paired LOSO differences |
| `plots/piecewise/kyoto_algorithm1_phases.png` | `data/kyoto2010flower.txt` via `data/kyoto_algorithm1_phases.csv`, `data/kyoto_algorithm1_curves.csv` (`scripts/kyoto_algorithm1_phases.py`) | Fig. 11, Algorithm 1 phases, rate, equilibria, boundary stability |
| `plots/piecewise/kyoto_algorithm1_phase_space.png` | same, plus `data/kyoto_algorithm1_surrogates.csv` | Fig. 12, dD/dt vs D and shuffled-surrogate comparison |
| `plots/piecewise/kyoto_algorithm1_holdout.png` | `data/kyoto_algorithm1_holdout.csv`, `data/kyoto_algorithm1_phases.csv` | Fig. 13, 1950-cutoff extrapolation |
| `plots/piecewise/kyoto_spectrum_cycles.png` | `data/kyoto2010flower.txt` via `data/kyoto_spectrum_cycles{,_summary}.csv` (`scripts/kyoto_spectrum_cycles.py`, drawn by `scripts/plot_kyoto_spectrum.py`) | Not in report; H64 cycle check (spectrum vs white, AR(1) and power-law surrogates) |
| `plots/chill_full/winter_cancel.png` | `data/winter_cancel_{station,summary,fits}.csv` (`scripts/winter_cancel_whatif.py`, drawn by `scripts/plot_winter_cancel.py`) | Fig. 15 (§9.1), H65 winter warming cancelling spring warming |
| `plots/chill_full/winter_whatif.png` | `data/winter_whatif_station.csv`, `data/winter_cancel_fits.csv` (same scripts) | Fig. 16 (§9.2), H65 uniform-warming scenarios |
| `plots/duration/duration_mechanism.png` | `data/duration_mechanism_{station,summary,split,panel}.csv` (`scripts/duration_mechanism.py`, drawn by `scripts/plot_duration_mechanism.py`) | Fig. 4 (§5.1), H66 bloom-duration mechanism test |
| `plots/kuroshio/kuroshio_residual_test.png` | `data/raw/kuroshio/{kuro_slat,ksur}.txt` via `data/kuroshio_{season_index,did,summary,holdout,placebo}.csv` (`scripts/kuroshio_residual_test.py`, drawn by `scripts/plot_kuroshio.py`) | Fig. 19 (§11), H67 Kuroshio residual test |
| `plots/window_sensitivity/window_sensitivity.png` | `data/window_sensitivity_{pieces,trends,sliding}.csv` (`scripts/window_sensitivity.py`, drawn by `scripts/plot_window_sensitivity.py`) | Fig. 17 (§10), H68 sensitivity in 5-year pieces |
| `plots/window_sensitivity/sensitivity_heatsum.png` | `data/sensitivity_heatsum_tests.csv` (`scripts/sensitivity_heatsum.py`, drawn by `scripts/plot_sensitivity_heatsum.py`) | Not in report (replaced by sensitivity_explanations.png); H69 heat-sum formula |
| `plots/window_sensitivity/sensitivity_chill.png` | `data/sensitivity_chill_tests.csv` (`scripts/sensitivity_chill.py`, drawn by `scripts/plot_sensitivity_chill.py`) | Not in report (numbers in §10.1); H70 chill-dependent requirement |
| `plots/window_sensitivity/sensitivity_explanations.png` | `data/sensitivity_remaining_tests.csv`, `data/sensitivity_chill_tests.csv` (`scripts/sensitivity_remaining.py`, drawn by `scripts/plot_sensitivity_remaining.py`) | Fig. 18 (§10.1), H69–H71 summary of explanations |
| `plots/chill_pilot/chill_threshold_pilot.png` | `scripts/plot_chill_pilot.py` (refits M2 via `scripts/chill_threshold_pilot.py`) | `chill_pilot_station_slopes.csv`, `chill_pilot_switch.csv`, `chill_pilot_scores.csv`; phenology, species audit, `jma_daily_nov_may_available.csv` | Pilot of the pre-specified chill-threshold study (H61); 17 stations. |
| `plots/chill_full/chill_threshold_full.png` | `scripts/plot_chill_pilot.py --full` (refits M2 via `scripts/chill_threshold_full.py`) | `chill_full_station_slopes.csv`, `chill_full_switch.csv`, `chill_full_scores.csv`; phenology, species audit, `jma_daily_nov_may_available.csv`, `jma_daily_full_network_obsdl.csv` | Full-network chill-threshold study (H62); 81 stations. |
