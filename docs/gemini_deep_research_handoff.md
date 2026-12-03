# Gemini Deep Research handoff: cherry phenology model

## Purpose

Use the project’s results as the starting point. Search current scientific
literature and propose a prioritized, biologically defensible next research
plan for Japanese cherry first- and full-bloom prediction. Focus on chilling,
forcing, nonlinear temperature response, temperature extremes, maritime
influence, and the path to future-climate prediction. Do not restart the
limit-cycle/recurrence investigation.

## Current status

For the compact current state, read [`PROJECT_STATUS.md`](PROJECT_STATUS.md). H44's three-season hourly pilot and corrected chill-hour totals are now included there and in the research log.

- Historical JMA phenology and daily mean temperatures show strong temperature
  associations, but a simple 400-degree-day rule is not calibrated.
- Daily JMA mean temperature is available for 20 stations over November--May.
  Open-Meteo daily mean temperature was compared with JMA and has substantial
  station/month bias; it is not interchangeable with JMA.
- A learned/shared thermal-time response and ordered first/full thresholds have
  been tested. These process models did not beat the linear baseline reliably;
  station calibration matters, and the daily-mean chilling proxy has not shown
  a consistent transfer benefit.
- A nested three-period test of JMA-derived temperature-distribution features
  produced small and inconsistent gains over the February--March mean model.
- A matching 18-station nested screen first selected Open-Meteo pre-bloom
  maximum temperature, and sometimes minimum temperature. Humidity, pressure,
  and sunshine were not selected; precipitation was selected once without a
  meaningful outer-fold gain.
- JMA daily Tmax/Tmin have now been fetched for 10,078 of 10,080 requested
  station-months. The two failed Matsue months (March 1953 and December 1954)
  do not overlap the modeled pre-bloom windows. In direct pre-bloom comparisons,
  Open-Meteo minus JMA has substantial, station-varying offsets: JMA-minus-OM
  mean bias is +1.78 C for Tmax and +0.62 C for Tmin. Frost-day-count MAE is
  3.20 days per 31-day window.
- A nested source-comparison screen on a common 18-station, 1,198 station-year
  panel selected JMA-observed Tmax in all four 1991--2024 first/full-bloom
  folds. Median station RMSE improved in those periods, from 3.17 to 2.32 days
  and 3.94 to 2.76 for first bloom, and from 3.31 to 2.60 and 3.99 to 3.24 for
  full bloom. The 1981--1990 folds selected Open-Meteo features and showed no
  clear gain. Treat this as period-dependent predictive evidence, not a causal
  result.
- Altitude values are gridded estimates for 18 sites. Coast distance is not
  validated, and no Kuroshio/SST index or future-climate projection is present.

## What the literature review should deliver

1. Identify established dormancy/chilling and forcing models used for *Prunus*
   and Japanese cherry, including assumptions, input resolution, calibration
   data, and known failures under warming.
2. Assess temperature-response functions (degree-day, sigmoid, beta-type,
   Wang--Engel/Wang--Lancashire, or alternatives) and which are defensible for
   this species and these observations.
3. Evaluate whether humidity, pressure, precipitation, sunshine, altitude,
   coastal distance, and Kuroshio influence have plausible direct effects or
   should be treated as proxies for local temperature regimes.
4. Recommend a small set of preregisterable comparisons and validation splits
   that address feature-selection leakage, station-specific thresholds, and
   transfer to unseen stations.
5. Identify feasible public Japanese station, gridded, SST/ocean-current, and
   downscaled future-climate datasets. State resolution, period, access method,
   and whether each needs a substantial fetch.
6. Separate what can be done with present data from analyses requiring new
   observations, metadata, or climate data. Link and cite primary papers and
   authoritative dataset documentation; do not infer that a covariate matters
   simply because it is available.

## Compact default packet for AI recommendations

For a focused recommendation request, attach no more than these five documents:

1. `PROJECT_STATUS.md` — current evidence and project decision point.
2. `FINAL_REPORT_BRIEF.md` — scope and scientific guardrails.
3. `reportNew.tex` — what the report already says.
4. `claims_ledger.csv` — traceable result summaries and sources.
5. This handoff — the literature-search task and requested output.

Add `reference_paper_notes.md` only if the model needs the detailed tipping-paper comparison. Add `data_inventory.md` only when asking it to assess data access. Do not attach raw CSVs or scripts for a literature-based recommendation unless the model identifies a specific result that needs checking. `research_log.md` is the audit trail if the compact packet is insufficient.

As of 2026-11-12, analysis is complete through H44 and the project is in report-finalization. After the professor reviews the report, recommendations should compare (a) closing the analysis and preparing the presentation, (b) the gated Kyoto hourly extension requiring at least 25 qualifying seasons, and (c) a separately scoped multi-station study focused on species metadata and out-of-sample transfer.

## Exact files to attach

### Essential project context

- `archive/docs/suggestions.txt` (original supplied research prompt; optional context)
- `docs/PROJECT_STATUS.md`
- `docs/research_log.md`
- `docs/data_inventory.md`
- `docs/research_roadmap.md`
- `docs/reportNew.tex`
- `docs/gemini_deep_research_handoff.md`

### Compact evidence tables

- `data/daily_thermal_baseline_scores.csv`
- `data/shared_two_threshold_scores.csv`
- `data/jma_chill_forcing_validation_scores.csv`
- `data/jma_hourly_kyoto_pilot.csv`
- `data/jma_hourly_kyoto_2022_23.csv`
- `data/jma_hourly_kagoshima_2022_23.csv`
- `data/temp_dist_nested_scores.csv`
- `data/env_dist_nested_scores.csv`
- `data/jma_extremes_validation_summary.csv`
- `data/jma_extremes_prebloom_validation_by_station.csv`
- `data/jma_extremes_nested_scores.csv`
- `data/weather_source_daily_validation_summary.csv`
- `data/station_geography.csv`

### Reproducibility scripts (optional)

No scripts are needed for a literature-focused plan. If Gemini needs to inspect
the new max/min validation method, attach only:

- `scripts/validate_jma_extremes_vs_openmeteo.py`
- `scripts/validate_jma_extremes_nested.py`

JMA max/min validation is complete; its source-agreement and nested-score
summaries are included above. The large raw daily files
(`data/jma_daily_nov_may_available.csv` and
`data/openmeteo_multivar_nov_may.csv`) are not needed for a literature-focused
plan; attach them only if Gemini is also being asked to inspect raw data.
