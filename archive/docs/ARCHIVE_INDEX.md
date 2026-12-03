# Archive index

Files here were moved from the active project tree on 2026-11-02. They were archived, not deleted. The active entry points are `docs/PROJECT_STATUS.md`, `docs/research_log.md`, `docs/research_roadmap.md`, `docs/data_inventory.md`, and `docs/plot_lineage.md`.

The archived scripts are retained as historical/prototype code and may not run from their new location because they expect repository-root-relative paths. Restore them to their original `scripts/` path before attempting to rerun.

## `archive/data/`

- `JMA-kaggle_dataest/temp`: one-byte temporary placeholder.
- `jma_daily_observed.csv`, `jma_daily_kyoto_pilot.csv`: superseded small early weather extracts.
- `jma_daily_download.log`, `jma_daily_streaming.log`: retrieval logs; validation summaries and failure manifests remain active.
- Prediction-level detail tables whose compact scores/summaries remain under `data/`: `chill_force_grid_predictions.csv`, `env_dist_nested_predictions.csv`, `jma_chill_forcing_candidate_predictions.csv`, `jma_chill_forcing_validation_predictions.csv`, `jma_extremes_nested_predictions.csv`, `jma_rolling_origin_predictions.csv`, `temp_dist_model_predictions.csv`, and `temp_dist_nested_predictions.csv`.
- `window_boundary_bootstrap_replicates.csv`: replicate-level detail; the summary interval table remains active.

## `archive/docs/`

- `project_summary.md`, `project_file_audit.md`, `research_architecture_plan.md`: superseded/duplicative summaries and plans.
- `Cherry Phenology Research Plan.md`, `suggestions.txt`: inherited research suggestions; useful as prompts, not authoritative findings.
- `Latitude.txt`, `README.txt`, `instructions.txt`, `cherryBlossoms_Notes.pdf`: original assignment and plotting notes, retained as provenance.

## `archive/scripts/`

- `fetch_jma_daily.py`, `fetch_jma_daily_pilot.py`: earlier retrieval generations; the broader streaming extraction is retained in `scripts/`.
- `fit_chill_force_grid.py`: exploratory grid experiment; its score summary remains active, detailed predictions are archived.
- `fit_chill_force_model.py`, `fit_chilling_forcing_model.py`: overlapping chilling/forcing prototypes not adopted in the current analysis.

## `archive/plots/`

Contains 169 plots not referenced by either current LaTeX report draft. Kept in their original relative directory structure. The active `plots/` directory retains 32 report-referenced candidate images. Some report paths still need correction before compilation; see `docs/plot_lineage.md`.

## Additional data and script curation (2026-11-02)

A second pass retained source observations, shared inputs, current report figure producers, weather retrieval/validation, compact score tables used by the current evidence handoff, and the H43/H44 work. The following completed or superseded analysis code and its non-source derived tables were moved here. They remain audit material; restore files to their original `scripts/` or `data/` paths before rerunning because several scripts use repository-relative paths.

- Legacy/early analysis scripts: `advanced_dynamics_aono.py`, `jma_common_window.py`, `jma_comprehensive_analysis.py`, `jma_deep_checks.py`, `jma_degree_day_model.py`, `jma_initial_analysis.py`, `kyoto_final_checks.py`, `kyoto_final_checks_fix.py`, `kyoto_master_analysis.py`, `phase2_theoretical_fit.py`, `roadmap_week1_validation.py`, `show_kaggle_data.py`, `step2_baseline_regressions.py`, `step3_engineered_features.py`, and `step4_physical_equation.py`.
- Completed diagnostics/model extensions: `check_oof_duration_response.py`, `check_shared_duration_window_mechanism.py`, `limit_cycle_power_analysis.py`, `shared_kernel_stability.py`, `shared_q10_refit_bootstrap.py`, `shared_threshold_calibration_curve.py`, `summarize_shared_threshold_calibration.py`, `shared_two_threshold_sensitivity_kernels.py`, `station_moving_equilibrium.py`, `station_physical_analysis.py`, `surrogate_loop_calibration.py`, `thermal_sensitivity_kernels.py`, `thermal_station_calibration_curve.py`, `fit_daily_thermal_response.py`, and `plot_daily_thermal_response.py`.
- Derived tables from those branches and other superseded diagnostics are under `archive/data/`. Source observations and the compact current comparison tables remain under `data/`. The calendar-block uncertainty result `data/window_mechanism_block_bootstrap.csv` was deliberately retained because it directly supports the reported seasonal-window mechanism uncertainty.

The archive is reversible and version controlled. Do not delete it until the report is finalized and its selected claims, figures, and reproducibility requirements are frozen.

Additional derived data files moved in the second pass (beyond the first-pass list above):

- Kyoto legacy/robustness: `kyoto_results.txt`, `kyoto_jma_degree_day_results.csv`, `kyoto_aono_rolling_cv.csv`, `kyoto_jma_nested_window_cv.csv`, `kyoto_temperature_robustness.csv`.
- Cycle, recurrence, and phase diagnostics: `limit_cycle_power.csv`, `limit_cycle_power_summary.csv`, `surrogate_loop_calibration.csv`, `derivative_free_dependence.csv`, `derivative_free_return_maps.csv`, `phase_space_oscillation_screen.csv`, `phase_space_recurrence_audit.csv`, `phase_space_smoothing_sensitivity.csv`, `recurrence_model_holdout_predictions.csv`, `recurrence_model_holdout_scores.csv`.
- Thermal response and calibration detail: `daily_thermal_response_curves.csv`, `daily_thermal_response_predictions.csv`, `daily_thermal_response_scores.csv`, `shared_kernel_stability.csv`, `shared_kernel_stability_daily.csv`, `shared_q10_refit_bootstrap.csv`, `shared_threshold_calibration_curve.csv`, `shared_threshold_calibration_summary.csv`, `shared_two_threshold_sensitivity_kernels.csv`, `thermal_sensitivity_kernels.csv`, `thermal_station_calibration_scores.csv`, `thermal_station_calibration_summary.csv`, `oof_duration_response_check.csv`, `shared_duration_window_mechanism.csv`.
- Station diagnostics: `station_moving_equilibrium.csv`, `station_moving_equilibrium_jma.csv`, `station_restoring_force.csv`, `station_restoring_force_jma.csv`, `station_duration_slope_latitude.csv`, `station_duration_temperature_slope_latitude_jma.csv`.

All archived data remain in their original relative path under `archive/data/`. `data_inventory.md` records their interpretation and updated locations.
