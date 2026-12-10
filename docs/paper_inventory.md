# Inventory for the paper: reports, plots, scripts and data

Checked and trimmed 10 December 2026; the files removed are in commit 30cbf46. The final report is `docs/report.tex` (25 pages); `docs/report_short.tex` (15 pages) uses the same 22 plots.

## How this was checked

- **Report PDFs.** Every image embedded in all six of my report PDFs was matched pixel for pixel to a file in `plots/`. All matched.
- **Report sources.** `CherryBlossomDec9.pdf` and `CherryBlossomShort.pdf` match fresh builds of `report.tex` and `report_short.tex` word for word.
- **Claims.** Every file named in `docs/claims_ledger.csv` (53 claims) was traced. So was every claim still present in the current report.
- **The trim itself.** I built a copy of the repo as it would look after the trim: no `archive/`, with the needed archive files moved back and the edits in section 7 applied. Every kept script that needs no network was rerun in that copy, 60 runs in all.
  - All 60 ran without errors.
  - Every data file they rewrote is identical to the committed one or has the same values, apart from the four noted in section 8.
  - Regenerated figures differ only in rendering (fonts, anti-aliasing, a few pixels of margin); I checked several by eye.
  - The six download scripts were not run. Their input files are all kept.

## 1. Reports

### Mine, in date order

| Date | File now | Pages | Content |
|---|---|---|---|
| 6 Oct | `reportCollectionSentToProfessorTillNow/CherryBlossom.pdf` | 11 | First interim (with Siddharth): dynamics, cycles, thermal pilot |
| 12 Nov | `docs/InterimReportNov12.pdf` | 18 | Long interim with appendix plates |
| 14 Nov | `CherryBlossom Interim Report.pdf` | 8 | Short interim |
| 3 Dec | `CherryBlossomDec_3.pdf` (untracked) | 18 | Adds phase-wise parameter tests and the winter bend |
| 9 Dec | `CherryBlossomDec9.pdf` (untracked) | 25 | Final full report = `docs/report.tex` |
| 9 Dec | `CherryBlossomShort.pdf` (untracked) | 15 | Final short report = `docs/report_short.tex` |

### Other documents

- **Teammate's reports:** `nld_detailed_report.pdf` (14 Nov), `nld_dynamics_summary.pdf` (30 Nov) and `multipiece_report.pdf` (4 Dec, untracked). Their plots come from `teammate_gen_sakura_plots.ipynb`.
- **Professor's original brief:** `docs/assignment/instructions.txt` and `docs/assignment/cherryBlossoms_Notes.pdf`.
- **Reference paper:** `docs/jb_etal_chaos_tippingpts.pdf`.

## 2. Plots (47 in `plots/`)

### A. Final report (22)

| Fig. | Plot | Made by (scripts/) |
|---|---|---|
| 1 | `doy_trends_split.png` | `kyoto_corrected_analysis.py` |
| 2 | `kyoto_jma_march_fit.png` | `jma_temperature_sensitivity.py` (held-out error from `roadmap_week1_validation.py`) |
| 3 | `latitude_regressions.png` | `jma_latitude_analysis.py` |
| 4 | `duration/duration_mechanism.png` | `duration_mechanism.py` → `plot_duration_mechanism.py` |
| 5 | `phase_space_smoothing_sensitivity/{kyoto,wakkanai}_sensitivity.png`, `climate_adjusted_recurrence_summary.png` | `phase_space_smoothing_sensitivity.py`, `climate_adjusted_recurrence_test.py` |
| 6 | `matched_model_rmse.png` | `validate_daily_thermal_baseline.py` + `fit_daily_thermal_response.py` → `fit_shared_two_threshold_model.py` → `plot_shared_two_threshold_response.py` |
| 7 | `piecewise/kyoto_phase_ramps.png` | `kyoto_piecewise_parameter_phases.py` → `plot_piecewise_results.py` |
| 8 | `piecewise/tanh_station_holdout.png` | `paper_nld_tanh_holdout.py` → `plot_piecewise_results.py` |
| 9 | `piecewise/sigmoid_temperature_holdout.png` | `species_piecewise_temperature_test.py` → `plot_piecewise_results.py` |
| 10 | `piecewise/loso_phase_ramp.png` | `loso_species_phase_ramp.py` → `plot_piecewise_results.py` |
| 11–13 | `piecewise/kyoto_algorithm1_{phases,phase_space,holdout}.png` | `kyoto_algorithm1_phases.py` → `plot_piecewise_results.py` |
| 14 | `chill_full/chill_threshold_full.png` | `chill_threshold_pilot.py` → `chill_threshold_full.py` → `plot_chill_pilot.py --full` |
| 15–16 | `chill_full/winter_cancel.png`, `winter_whatif.png` | `winter_cancel_whatif.py` → `plot_winter_cancel.py` |
| 17 | `window_sensitivity/window_sensitivity.png` | `window_sensitivity.py` → `plot_window_sensitivity.py` |
| 18 | `window_sensitivity/sensitivity_explanations.png` | `sensitivity_chill.py`, `sensitivity_remaining.py` → `plot_sensitivity_remaining.py` |
| 19 | `kuroshio/kuroshio_residual_test.png` | `kuroshio_residual_test.py` → `plot_kuroshio.py` |
| 20 | `histogram_full_trends.png` | `jma_trend_histogram.py` |

### B. Interim reports only (24)

| Plots | Made by | Used in |
|---|---|---|
| `JMA-102_cities_plots/advanced_dynamics/{001_Wakkanai,066_Kyoto}_advanced.png` | `advanced_dynamics_102.py` | 6 Oct |
| `phase_space_smoothing_sensitivity/{kagoshima,osaka}_sensitivity.png` | `phase_space_smoothing_sensitivity.py` | 6 Oct |
| `expanded_phase_space_audit/wakkanai_phase_audit.png` | `expanded_phase_space_audit.py` | 6 Oct |
| `phase_space_oscillation_screen/*` (4) | `phase_space_oscillation_screen.py` | 6 Oct, 12 Nov |
| `phase_space_recurrence_audit/*` (4) | `phase_space_recurrence_audit.py` | 6 Oct, 12 Nov |
| `recurrence_model_holdout/*` (4) | `validate_recurrence_models.py` | 6 Oct, 12 Nov |
| `jma_chill_forcing_candidates.png` | `jma_chill_forcing_candidates.py` | 6 Oct, 12 Nov |
| `jma_chill_forcing_validation.png` | `validate_chill_forcing_models.py` | 6 Oct, 12 Nov |
| `geographic_trend_bootstrap.png` | `geographic_trend_uncertainty.py` | 6 Oct |
| `duration_thermal_oof_slopes.png` | `duration_regional_sensitivity.py` | 6 Oct, 12 Nov |
| `network_common_modes.png` | `network_common_modes.py` | 6 Oct |
| `jma_weather_station_map.png` | `jma_latitude_analysis.py` | 12 Nov |
| `shared_two_threshold_response.png` | `plot_shared_two_threshold_response.py` | 12 Nov |

### C. In no report

**Deleted (7):**
- `chill_pilot/chill_threshold_pilot.png`
- `derivative_free_return_maps.png`
- `kyoto_observed_doy_vs_temperature.png`
- `step1_doy_vs_year.png`
- `temperature_sensitivity.png`
- `window_sensitivity/sensitivity_heatsum.png`
- `window_sensitivity/sensitivity_chill.png`

**Kept for now:** `piecewise/kyoto_spectrum_cycles.png` (the Kyoto cycles check, H64).

## 3. Scripts

### Kept: 59 already in `scripts/`, 7 moved back from `archive/scripts/`, and 4 restored

- **Data preparation:**
  - `build_station_year_table`, `fill_coordinates`, `update_jma_coordinates`
  - `resolve_jma_daily_stations`, `fetch_jma_daily_streaming`, `prepare_seasonal_weather`, `build_jma_weather_table`
  - `fetch_jma_daily_full_network`, `read_jma_obsdl`, `fetch_jma_daily_extremes`
- **Final-report figures:** every script named in table A.
- **Final-report numbers only:**
  - `analyze_station_march_temperature`, `jma_window_robustness`, `geographic_trend_uncertainty`
  - `rematch_station_temperature_windows`, `robustness_seasonal_windows`, `validate_recurrence_models`
  - `h44_hourly_reconstruction_check`, `chill_threshold_checks`, `sensitivity_heatsum`
- **Moved back from `archive/scripts/`, because the final report needs them:**
  - `kyoto_master_analysis`: Kyoto trend slopes and the Aono temperature fit
  - `roadmap_week1_validation`: the 47-year Kyoto holdout and the Aono/JMA overlap
  - `jma_deep_checks`: network trend shares
  - `jma_degree_day_model`: the 400-degree-day baseline
  - `station_physical_analysis`: restoring-force fits
  - `station_moving_equilibrium`: the moving-equilibrium model
  - `fit_daily_thermal_response`: imported by `fit_shared_two_threshold_model`, which is broken in the repo today because of this
- **Interim-only:** `advanced_dynamics_102`, `audit_advanced_dynamics_stations`, `expanded_phase_space_audit`, `phase_space_oscillation_screen`, `phase_space_recurrence_audit`, `jma_chill_forcing_candidates`, `validate_chill_forcing_models`, `validate_thermal_models_both_stages`, `duration_regional_sensitivity`, `network_common_modes`
- **Restored from the session logs** (each was first run as a one-off command):
  - `paper_nld_tanh_holdout`: the tanh results behind Figure 8
  - `build_species_audit`: the station-year species table used by Figures 8–10 and the winter study
  - `build_station_move_events`: weather-station moves, read by the winter study
  - `fetch_jma_seasonal_extension.sh`: the three download commands for the seasonal JMA extract
- **H64, kept for now:** `kyoto_spectrum_cycles`, `plot_kyoto_spectrum`. They reproduce fine.

### Deleted: 22

- **Open-Meteo, the older weather source:** `build_station_weather_table`, `fetch_temperatures`, `fetch_openmeteo_daily_seasonal`, `fetch_openmeteo_multivar`, `validate_openmeteo_daily`, `validate_weather_sources`, `compute_station_geography`
- **Temperature-distribution tests:** `engineer_temperature_features`, `engineer_temp_distribution_features`, `screen_temperature_distribution_partial_correlations`, `validate_temp_distribution_models`, `validate_temp_distribution_nested`, `validate_env_distribution_nested`, `validate_jma_extremes_nested`, `validate_jma_extremes_vs_openmeteo`
- **Other:** `block_bootstrap_window_mechanism`, `window_boundary_bootstrap`, `derivative_free_phase_analysis`, `kyoto_transition_models`, `step1_clean_explore`
- **Plots that were replaced:** `plot_sensitivity_heatsum`, `plot_sensitivity_chill`

None of these is imported by a kept script, and none of their outputs is read by one.

## 4. Data (`data/`)

### Deleted: 34 files, 47 MB

- **Open-Meteo:**
  - `openmeteo_daily_nov_may.csv` (33 MB), `openmeteo_daily_nov_may_failures.csv`, `openmeteo_multivar_failures.csv`
  - `weather_source_{daily,monthly}_validation{,_summary}.csv` (4 files)
  - `station_geography.csv`, `jma_temperatures.csv` (despite its name, Open-Meteo monthly data)
  - `station_year_weather.csv`, `station_year_weather_validation.txt`
- **Temperature-distribution tests:**
  - `temp_distribution_{features,feature_audit,partial_correlations}.csv`
  - `temp_dist_{model,nested}_{scores,summary}.csv`
  - `env_dist_nested_{scores,summary}.csv`
  - `jma_extremes_nested_{scores,summary}.csv`
  - `jma_extremes_daily_validation_by_station.csv`, `jma_extremes_prebloom_feature_validation.csv`, `jma_extremes_prebloom_validation_by_station.csv`, `jma_extremes_validation_summary.csv`
- **Other:**
  - `kyoto_transition_{models,bootstrap}.csv`, `kyoto_temperature_slope_transition{,_predictions}.csv`
  - `window_boundary_bootstrap.csv`, `window_mechanism_block_bootstrap.csv`
  - `kyoto_cleaned.csv`, `chill_force_grid_scores.csv`

### Keep: everything else

- **Raw inputs:**
  - the Kaggle bloom tables, the Aono Kyoto files
  - `raw/jma_obsdl/batch1–6.csv`, `raw/kuroshio/*`, the hourly JMA files
  - `jma_sakura_004/005.csv`, the station-history files
- **Outputs of kept scripts.**
- **Results first made by one-off commands**, now rebuilt by the restored scripts in section 3.
- **Local-only files:** `jma_daily_full_network_obsdl.csv` is gitignored and rebuilt by `read_jma_obsdl.py`. I checked that the rebuild is byte-identical.

## 5. The `archive/` folder (263 tracked files, 134 MB), now removed

**Moved out (28 files):**
- **7 scripts** → `scripts/`, listed in section 3.
- **19 result files** → `data/`:
  - `kyoto_results.txt`, `kyoto_jma_nested_window_cv.csv`, `kyoto_temperature_robustness.csv`, `kyoto_aono_rolling_cv.csv`, `jma_rolling_origin_predictions.csv`
  - `kyoto_jma_degree_day_results.csv`, `station_restoring_force_jma.csv`, `station_moving_equilibrium_jma.csv`, `station_duration_temperature_slope_latitude_jma.csv`
  - `recurrence_model_holdout_{scores,predictions}.csv`, `phase_space_{smoothing_sensitivity,oscillation_screen,recurrence_audit}.csv`
  - `jma_chill_forcing_{candidate,validation}_predictions.csv`, `daily_thermal_response_{scores,predictions,curves}.csv`
- **2 professor files** → `docs/assignment/`: `instructions.txt` and `cherryBlossoms_Notes.pdf`.

**Deleted the other 235 files** (134 MB): 169 old plots, 30 data files, 28 scripts and 8 planning documents. No report and no kept script uses them.

## 6. `docs/`

**Kept:**
- `report.tex`, `report_short.tex`, `report_walkthrough.md`
- `research_log.md`, `claims_ledger.csv`, `plot_lineage.md`, `data_inventory.md`
- `jma_bulk_download_steps.md` (how the raw batches were downloaded)
- `chill_threshold_study_plan.md` (the pre-registered winter study)
- `InterimReportNov12.pdf`, `jb_etal_chaos_tippingpts.pdf`, this file

**Deleted (old planning and hand-off notes):**
- `PROJECT_STATUS.md`, `next_chat_handoff.md`, `gemini_deep_research_handoff.md`
- `next_directions_plan.md`, `research_roadmap.md`, `Suggestionsnew.txt`, `discrepancies.md`

**Kept for now:** `piecewise_review.md` (what the professor's piecewise request meant) and `reference_paper_notes.md` (a summary of the reference paper).

## 7. Fixes made in the same commit

1. **`jma_temperature_sensitivity.py`:** reads the Kyoto holdout file from `data/`, defaults to the JMA weather table (so Figure 2 no longer needs `WEATHER_FILE`), and writes its station slopes to `station_temperature_slopes_ci_jma.csv` instead of overwriting `station_physical_analysis.py`'s `station_temperature_sensitivity_jma.csv`.
2. **`station_physical_analysis.py` and `station_moving_equilibrium.py`:** default to the JMA weather table. `station_physical_analysis.py` no longer runs its Open-Meteo degree-day comparison, which downloaded weather and is in no report.
3. **`claims_ledger.csv`:** moved files point to their new paths; CL18 uses `station_restoring_force_jma.csv`; deleted plots are listed as `none`; CL14 and CL23 are marked not reported.
4. **`plot_lineage.md`, `data_inventory.md` and `README.md`:** rewritten or updated for the trimmed repository.

## 8. Things to know for the paper

- **Restored scripts.**
  - The tanh and move-event scripts rebuild the committed files byte for byte.
  - The species audit also matches byte for byte when given the species list it would read from JMA's decade tables. Its first real run downloads those eight pages; run it once to confirm.
  - The seasonal download was not rerun.
- **Hand-compiled table:** `station_history_audit.csv` was built by hand from JMA and municipal sources (H47–H52). No script makes it, and none reads it.
- **Raw JMA downloads:** the station metadata zip and `jma_station_discontinuities.csv`. Their URLs are in `data_inventory.md` and at the top of `build_station_move_events.py`.
- **Two saved results are older than the current data:**
  - **`kyoto_jma_degree_day_results.csv`** has 37 years. Rerun today it has 72, with errors of 6.6 days (degree-day) against 3.4 (linear). The report gives no number for this, and the conclusion holds.
  - **The Kyoto holdout** gains a 2025 row on rerun. The error stays 2.524 days.
- **Rebuilding the JMA weather table** adds monthly columns. All existing columns are identical.
- **`station_temperature_sensitivity.csv`** (19 stations, Open-Meteo) is no longer written or read by any script. It can be deleted.
- **The download scripts** (`fetch_*`, `resolve_jma_daily_stations`, `fill_coordinates`, `update_jma_coordinates`) need the network and were not rerun.
