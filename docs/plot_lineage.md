# Plot lineage

Updated 2026-12-10, after the repository was trimmed. `plots/` holds 47 images: the 22 in the final report (`docs/report.tex` and `docs/report_short.tex`), 24 that appear only in the interim reports, and one that is in no report (the Kyoto cycles check). Every image in the six report PDFs was matched pixel for pixel to a file here.

Run scripts from the repository root. Where two scripts are listed, the first writes the result tables and the second draws the plot. The report includes figures as `images/<file name>`; copy these files into the Overleaf `images/` folder.

Some scripts also write plots that are not kept (for example `kyoto_corrected_analysis.py`, `jma_temperature_sensitivity.py`, `station_physical_analysis.py`, `station_moving_equilibrium.py`, and the station portrait scripts, which write one image per station). Leave those uncommitted.

## Final report

| Fig. | Plot | Script(s) | Main inputs |
|---|---|---|---|
| 1 | `doy_trends_split.png` | `kyoto_corrected_analysis.py` | `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt` |
| 2 | `kyoto_jma_march_fit.png` | `jma_temperature_sensitivity.py` | `data/station_year_weather_jma.csv`; held-out error from `data/kyoto_jma_nested_window_cv.csv` (`roadmap_week1_validation.py`) |
| 3 | `latitude_regressions.png` | `jma_latitude_analysis.py` | Kaggle first/full bloom tables, `station_coords_template.csv` |
| 4 | `duration/duration_mechanism.png` | `duration_mechanism.py` → `plot_duration_mechanism.py` | phenology, JMA weather |
| 5 | `phase_space_smoothing_sensitivity/{kyoto,wakkanai}_sensitivity.png` | `phase_space_smoothing_sensitivity.py` | Kaggle bloom tables |
| 5 | `climate_adjusted_recurrence_summary.png` | `climate_adjusted_recurrence_test.py` | `data/station_year_weather_jma.csv` |
| 6 | `matched_model_rmse.png` | `fit_shared_two_threshold_model.py` → `plot_shared_two_threshold_response.py` | phenology, JMA daily weather; imports `fit_daily_thermal_response.py` |
| 7 | `piecewise/kyoto_phase_ramps.png` | `kyoto_piecewise_parameter_phases.py` → `plot_piecewise_results.py` | Aono Kyoto files |
| 8 | `piecewise/tanh_station_holdout.png` | `paper_nld_tanh_holdout.py` → `plot_piecewise_results.py` | phenology, species audit |
| 9 | `piecewise/sigmoid_temperature_holdout.png` | `species_piecewise_temperature_test.py` → `plot_piecewise_results.py` | phenology, species audit, JMA weather |
| 10 | `piecewise/loso_phase_ramp.png` | `loso_species_phase_ramp.py` → `plot_piecewise_results.py` | phenology, species audit, JMA weather |
| 11–13 | `piecewise/kyoto_algorithm1_{phases,phase_space,holdout}.png` | `kyoto_algorithm1_phases.py` → `plot_piecewise_results.py` | Aono Kyoto files |
| 14 | `chill_full/chill_threshold_full.png` | `chill_threshold_full.py` → `plot_chill_pilot.py --full` | phenology, species audit, `jma_daily_nov_may_available.csv`, `jma_daily_full_network_obsdl.csv`, `jma_weather_station_move_events.csv` |
| 15–16 | `chill_full/winter_cancel.png`, `chill_full/winter_whatif.png` | `winter_cancel_whatif.py` → `plot_winter_cancel.py` | outputs of `chill_threshold_full.py` |
| 17 | `window_sensitivity/window_sensitivity.png` | `window_sensitivity.py` → `plot_window_sensitivity.py` | phenology, JMA daily weather |
| 18 | `window_sensitivity/sensitivity_explanations.png` | `sensitivity_chill.py`, `sensitivity_remaining.py` → `plot_sensitivity_remaining.py` | phenology, JMA daily weather |
| 19 | `kuroshio/kuroshio_residual_test.png` | `kuroshio_residual_test.py` → `plot_kuroshio.py` | `data/raw/kuroshio/`, phenology, JMA weather |
| 20 | `histogram_full_trends.png` | `jma_trend_histogram.py` | Kaggle bloom tables |

## Interim reports only

| Plot | Script | Report |
|---|---|---|
| `JMA-102_cities_plots/advanced_dynamics/{001_Wakkanai,066_Kyoto}_advanced.png` | `advanced_dynamics_102.py` | 6 Oct |
| `phase_space_smoothing_sensitivity/{kagoshima,osaka}_sensitivity.png` | `phase_space_smoothing_sensitivity.py` | 6 Oct |
| `expanded_phase_space_audit/wakkanai_phase_audit.png` | `expanded_phase_space_audit.py` | 6 Oct |
| `phase_space_oscillation_screen/{kyoto,wakkanai,kagoshima,osaka}_trend_period_screen.png` | `phase_space_oscillation_screen.py` | 6 Oct, 12 Nov |
| `phase_space_recurrence_audit/{kyoto,wakkanai,kagoshima,osaka}_recurrence.png` | `phase_space_recurrence_audit.py` | 6 Oct, 12 Nov |
| `recurrence_model_holdout/{kyoto,wakkanai,kagoshima,osaka}_heldout_predictions.png` | `validate_recurrence_models.py` | 6 Oct, 12 Nov |
| `jma_chill_forcing_candidates.png` | `jma_chill_forcing_candidates.py` | 6 Oct, 12 Nov |
| `jma_chill_forcing_validation.png` | `validate_chill_forcing_models.py` | 6 Oct, 12 Nov |
| `geographic_trend_bootstrap.png` | `geographic_trend_uncertainty.py` | 6 Oct |
| `duration_thermal_oof_slopes.png` | `duration_regional_sensitivity.py` | 6 Oct, 12 Nov |
| `network_common_modes.png` | `network_common_modes.py` | 6 Oct |
| `jma_weather_station_map.png` | `jma_latitude_analysis.py` | 12 Nov |
| `shared_two_threshold_response.png` | `plot_shared_two_threshold_response.py` | 12 Nov |

## In no report

| Plot | Script |
|---|---|
| `piecewise/kyoto_spectrum_cycles.png` | `kyoto_spectrum_cycles.py` → `plot_kyoto_spectrum.py` (H64 Kyoto cycles check) |

## Data built by restored scripts

Four sets of inputs were first made by one-off commands. Their code was recovered from the session logs and saved as scripts.
- The tanh and move-event scripts rebuild the committed files byte for byte.
- The species audit also matches byte for byte when given the species list it would read from the JMA pages; the download and page reading were not rerun.
- The seasonal download needs the network and was not rerun.

| Data | Script |
|---|---|
| `paper_nld_tanh_holdout_{scores,summary}.csv`, `paper_nld_tanh_cap_sensitivity.csv` | `paper_nld_tanh_holdout.py` |
| `station_year_species_audit.csv` | `build_species_audit.py` (downloads JMA's eight decade tables to `data/raw/jma_sakura003/` on first run) |
| `jma_weather_station_move_events.csv`, `jma_weather_station_history_summary.csv` | `build_station_move_events.py` |
| `jma_daily_seasonal_extension.csv` | `fetch_jma_seasonal_extension.sh` (the three original download commands) |
