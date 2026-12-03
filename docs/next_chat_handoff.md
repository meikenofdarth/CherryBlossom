> **Current-session authority:** Use [`FINAL_REPORT_BRIEF.md`](FINAL_REPORT_BRIEF.md) and [`FINAL_REPORT_PLAN.md`](FINAL_REPORT_PLAN.md) for the report scope and next steps. This handoff preserves older continuation notes; its “defer documentation” instruction and open-question list are superseded. H44 is now planned for the main text under the hourly addendum. See [`PROJECT_STATUS.md`](PROJECT_STATUS.md) and [`research_log.md`](research_log.md) for current results.

# Next Chat Handoff

## Project Goal

Study cherry blossom first bloom, full bloom and duration in Japan, then form the simplest defensible temperature-based physical-response model. Do not claim tipping points, bifurcations or an exact biological law.

## Current Adopted Model

The adopted model is the empirical Kyoto JMA temperature response:

$$
D_{Kyoto} = 119.55 - 2.878T_{March}
$$

Using 72 Kyoto JMA station-weather years:

- $R^2 = 0.720$
- slope 95% CI: **[−3.305, −2.450] days/$^\circ$C**
- $D$ is full-bloom DOY
- $T_{March}$ is JMA March mean temperature

This is an empirical physical-response model, not a complete plant-process equation.

## Strong Findings

- 102 JMA phenology stations, 1953-2025.
- Main comparison excludes Taiwan cherry, Kurile cherry and Kutchan.
- 73 Not stated stations in 1961-2010 have at least 40 valid years.
- 98.6% show earlier full bloom.
- The negative full-bloom result remains approximately 98% across three common windows.
- Official JMA coordinates are used for geographic analyses.
- Official JMA daily weather was collected for 20 stations, 1953-2024.
- Daily JMA rows: **85,216**.
- Joined eligible station-weather rows: **1,355**.
- Nara February/March 1953 is a documented JMA source gap.
- JMA duration-temperature examples: Kyoto +1.18, Fukuoka +1.37, Kagoshima +1.10, Aomori −0.21, Akita −0.10, Wakkanai −0.28 days/$^\circ$C.

## Models Tested But Not Adopted

### Fixed degree-day model

- Base temperature: $0^\circ$C
- Start: February 1
- Threshold: 400 degree-days
- JMA out-of-sample RMSE: **7.2938 days**
- Matched linear JMA model out-of-sample RMSE: **4.0473 days**
- Keep as a transparent rejected baseline.

### Autonomous restoring force

$$
\frac{dD}{dt} = -kD + c
$$

Selected station $R^2$ values were below 0.003. Treat as diagnostic only.

### Moving equilibrium

$$
D_t = a + \phi D_{t-1} + \beta T_t + \gamma t + e_t
$$

JMA results:

- moving-equilibrium median test RMSE: **4.3176 days**
- matched baseline median test RMSE: **4.0455 days**
- improvement at 9 of 19 stations
- all 19 relaxation confidence intervals include zero

Treat as exploratory only. No tipping-point claim.

## Limit-Cycle Follow-up (Exploratory, 2026-10-03)

Four representative stations (Kyoto, Wakkanai, Kagoshima and Osaka) were audited for coverage, smoothing sensitivity, detrended period peaks, recurrence/closure, and held-out model performance. The smooth phase paths do not consistently close; the period screen does not establish recurrence; and a training-selected periodic term beat the temperature-only model at only 1 of 8 station/bloom-stage pairs. Keep these results exploratory and do not claim an autonomous limit cycle.

Key outputs:

- `data/advanced_dynamics_station_audit.csv`
- `archive/data/phase_space_smoothing_sensitivity.csv`
- `archive/data/phase_space_oscillation_screen.csv`
- `archive/data/phase_space_recurrence_audit.csv`
- `archive/data/recurrence_model_holdout_scores.csv`
- `archive/data/recurrence_model_holdout_predictions.csv`
- `docs/research_log.md` entries H27-H30

## Key Files

- Current project status: [PROJECT_STATUS.md](PROJECT_STATUS.md)
- Research history: [research_log.md](research_log.md)
- Research priorities: [research_roadmap.md](research_roadmap.md)
- Plot lineage: [plot_lineage.md](plot_lineage.md)
- Reference paper notes: [reference_paper_notes.md](reference_paper_notes.md)
- Canonical phenology: `data/station_year_phenology.csv`
- Canonical JMA weather join: `data/station_year_weather_jma.csv`
- JMA November--May daily data: `data/jma_daily_nov_may_available.csv`
- JMA weather validation: `data/jma_weather_validation.txt`
- Kyoto equation results: `archive/data/kyoto_jma_degree_day_results.csv`
- JMA station sensitivity: `data/station_temperature_sensitivity_jma.csv`
- 73-station duration trend vs latitude: `data/station_duration_slope_latitude_jma.csv`
- 20-station duration-temperature slope vs latitude: `archive/data/station_duration_temperature_slope_latitude_jma.csv`
- JMA moving equilibrium: `archive/data/station_moving_equilibrium_jma.csv`

## Main Commands

```bash
python3 scripts/build_station_year_table.py
python3 scripts/build_jma_weather_table.py
WEATHER_FILE=data/station_year_weather_jma.csv python3 archive/scripts/station_physical_analysis.py
WEATHER_FILE=data/station_year_weather_jma.csv python3 scripts/jma_temperature_sensitivity.py
WEATHER_FILE=data/station_year_weather_jma.csv python3 archive/scripts/station_moving_equilibrium.py
python3 archive/scripts/jma_degree_day_model.py
python3 -m py_compile scripts/*.py
```

## Remaining Work

1. Verify the final numbers and remove stale Open-Meteo wording from any presentation material.
2. Decide whether the Kyoto equation should use March temperature or Feb-March temperature; March is the adopted form above.
3. Confirm the `Not stated = Yoshino` assumption from source documentation, or label it explicitly as an assumption.
4. Check whether recent Aono Kyoto observations overlap the JMA Kyoto series.
5. Prepare final figures and presentation.
6. Keep degree-day, restoring-force and moving-equilibrium results as exploratory comparisons.
7. The user's five-step limit-cycle/physical-model follow-up is complete. The report and research log summarize the expanded phase-space audit, climate-adjusted recurrence scan, first-bloom chilling/forcing candidates, chronological and station holdouts, and evidence threshold.
8. No robust climate-adjusted periodic signal survived the multiple-test correction, and the daily-mean thermal models transferred poorly to held-out stations. Do not call the smooth curves limit cycles.
9. Next work is data/model refinement: verify species labels and Aono/JMA overlap, then pursue hourly-temperature chill/forcing formulations only with nested out-of-sample validation. The user asked to defer documentation until all five steps were complete; the report and project notes have now been updated.

## Important Warnings

- Do not use the old mixed reconstructed/observed Kyoto temperature plots.
- Do not treat 102 stations as independent samples.
- Do not call the empirical equation a complete biological law.
- Do not claim that the reference paper proves tipping in the cherry data.
- Open-Meteo outputs are comparison data; JMA observations are preferred.

## Expanded Limit-Cycle Work (2026-10-04)

All five steps are complete. The 52-station geometry audit showed smoothing-sensitive endpoint/path ratios; the 20-station climate-adjusted period scan found no Holm-significant result among 40 station-stage series; and first-bloom physical candidates across eight JMA stations showed lower median error in chronological forcing tests but poor leave-one-station-out transfer. The sequential chill proxy rarely improved on forcing alone. See H31-H35 in [research_log.md](research_log.md) and the new expanded analysis section in [dynamical_analysis_report_v2.tex](dynamical_analysis_report_v2.tex).

Conclusion: the smooth curves are useful exploratory depictions, but current analyses do not establish recurrence or an attracting limit cycle. Daily mean temperatures and incomplete species labels limit interpretation of the thermal models. Follow-up should prioritize metadata checks and higher-resolution temperature inputs with nested held-out validation.

## Active Continuation (2026-11-02)

The bounded JMA hourly-temperature feasibility check for the Gemini chilling/forcing plan now includes Kyoto 2021--22, Kyoto 2022--23, and Kagoshima 2022--23. The retained one-off analysis is `scripts/h44_hourly_reconstruction_check.py`; it documents timestamp assignment, Linvill and piecewise-linear timing, daily-extrema matching, and chill-hour scoring. Each source file has 5,088 consecutive complete hourly records (quality 8, homogeneity 1), and each 5,040-hour interior season matches existing daily extrema. Correct observed 0--7.2 °C chill-hour counts are 1,790, 1,465, and 606. The piecewise method has lower hourly RMSE in all three seasons, but reconstructed chill counts remain biased and Kagoshima's total-error direction differs from Kyoto. Full metrics and limits are in H44 of `docs/research_log.md` and the corresponding block in `docs/research_roadmap.md`.

**Immediate next step:** The Kagoshima comparison is complete. Keep this as a narrow feasibility result; do not infer cultivar thresholds or launch a broad hourly fetch. If continuing the Gemini plan, use observed hourly data for any chill-portion diagnostic and design validation separately before constructing synthetic hourly histories. The user authorized a small script for this comparison; no additional script is needed for the completed task. Report writing was later authorized. Current direction: follow `docs/PROJECT_STATUS.md` and `docs/FINAL_REPORT_PLAN.md`; the H44 analysis is complete and the active report is `docs/reportNew.tex`. Finish the claim-to-ledger audit, then compile in Overleaf.

**Relevant files:** `docs/research_log.md` (H44), `docs/research_roadmap.md` (hourly feasibility gate), `scripts/h44_hourly_reconstruction_check.py`, `data/jma_daily_extremes.csv`, and the three Kyoto/Kagoshima hourly CSVs under `data/`.
