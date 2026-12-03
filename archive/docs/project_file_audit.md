# Project file audit

Snapshot of the working tree on 2026-10-23. This is an inventory and triage guide; no data, scripts, or plots were deleted or regenerated.

## What is here

- **85 Python scripts** and **117 CSV files** under `scripts/` and `data/`.
- Most CSVs are model predictions, scores, bootstrap draws, or intermediate feature panels. They are not 117 separate source datasets.
- The large files are mostly reusable source observations or prediction-level outputs: JMA seasonal daily mean (42.9 MB), Open-Meteo multivariable daily weather (37.3 MB), Open-Meteo daily mean weather (34.1 MB), chill/force grid predictions (33.4 MB), and daily kernel draws (24.1 MB).

## Current canonical inputs

- Phenology: `data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv`, `sakura_full_bloom_dates.csv`, and `station_coords_template.csv`.
- Kyoto historical record: `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt`, with cleaned analysis table `data/kyoto_cleaned.csv`.
- Station phenology panel: `data/station_year_phenology.csv`.
- JMA daily mean: `data/jma_daily_nov_may_available.csv`; station metadata in `data/jma_daily_station_ids.csv`.
- Open-Meteo daily mean and multivariable weather: `data/openmeteo_daily_nov_may.csv` and `data/openmeteo_multivar_nov_may.csv`.
- Distribution features and nested evaluations: `data/temp_distribution_features.csv`, `data/temp_dist_nested_scores.csv`, and `data/env_dist_nested_scores.csv` (plus their prediction and summary companions).
- Daily JMA max/min retrieval is complete for the modeled pre-bloom windows: `data/jma_daily_extremes.csv` has 305,578 rows, and the manifest has 10,078 of 10,080 requested station-months. The two remaining failures (Matsue March 1953 and December 1954) do not overlap the 1954--2024 pre-bloom windows. Source validation and a nested predictive follow-up are now complete.

## Script families and overlaps

- **Core table preparation:** `build_station_year_table.py`, `build_station_weather_table.py`, `build_jma_weather_table.py`, `prepare_seasonal_weather.py`, `engineer_temperature_features.py`, `engineer_temp_distribution_features.py`.
- **Temperature response and validation:** `fit_daily_thermal_response.py`, `validate_daily_thermal_baseline.py`, `validate_thermal_models_both_stages.py`, `fit_shared_two_threshold_model.py`, `validate_temp_distribution_nested.py`, `validate_env_distribution_nested.py`.
- **Climate/dynamics exploration:** `advanced_dynamics_*.py`, `phase_space_*.py`, `derivative_free_phase_analysis.py`, `validate_recurrence_models.py`, `climate_adjusted_recurrence_test.py`, `network_common_modes.py`.
- **Duration/geography and sensitivity:** `rematch_station_temperature_windows.py`, `duration_regional_sensitivity.py`, `shared_two_threshold_sensitivity_kernels.py`, `thermal_sensitivity_kernels.py`, `compute_station_geography.py`, `geographic_trend_uncertainty.py`.
- **Kyoto-specific analysis:** `kyoto_*.py` and the earlier `jma_*analysis.py` scripts.
- **Data retrieval variants:** `fetch_jma_daily.py`, `fetch_jma_daily_pilot.py`, `fetch_jma_daily_streaming.py`, `fetch_jma_daily_extremes.py`, `fetch_openmeteo_daily_seasonal.py`, `fetch_openmeteo_multivar.py`, `fetch_temperatures.py`. These scripts serve different generations/scopes and should not all be rerun interchangeably.
- **Exploratory/overlapping model generations:** `fit_chill_force_model.py`, `fit_chill_force_grid.py`, `fit_chilling_forcing_model.py`, and `jma_chill_forcing_candidates.py` overlap in purpose; the research log identifies which outputs were retained and which prototypes were not validated. Likewise, `validate_temp_distribution_models.py` is an earlier model screen, while the nested validator is the more relevant chronological screen.

The file names alone do not establish that two datasets are duplicates. Some are earlier snapshots, some are station/year subsets, and some contain different joins or filters. Keep them until their script dependencies and provenance are traced; treat the current canonical inputs above as the starting point for new work.

## What is complete versus pending

The station-season rematching, shared two-threshold fits, duration sensitivity kernels, and nested temperature-distribution screens are already represented by outputs and summarized in `docs/research_log.md`. Direct validation found sizeable station-varying offsets between Open-Meteo and JMA Tmax/Tmin. In a nested source comparison, JMA Tmax improved the baseline in four later-period bloom-stage folds; early folds did not show a clear gain. Geographic coast/Kuroshio work and the wider suggestions remain future directions, not prerequisites for this completed validation.

For this validation, the full default fetch ran: 10,078 of 10,080 station-month pages succeeded across 20 sites and 1953--2024. The two unresolved Matsue failures fall outside the modeled pre-bloom windows. No additional extrema download is needed for the current analysis. The final nested validation used a common 18-site, 1,198 station-year panel; its scores and scope are documented in H41 and the data inventory.

## Suggested working bundle

For the next local analysis, use `docs/research_roadmap.md`, `docs/research_log.md`, `docs/data_inventory.md`, `docs/suggestions.txt`, and `docs/gemini_deep_research_handoff.md` for context; the specific relevant scripts and score summaries are named in those documents. Avoid loading every prediction CSV or all daily source files unless an analysis needs the underlying rows.

For later Gemini Deep Research, follow the exact handoff list in `docs/gemini_deep_research_handoff.md`. Provide the compact research/context documents and selected score summaries, not the entire `data/` folder.
