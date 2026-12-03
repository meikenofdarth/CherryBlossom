# Project status: Japanese cherry blossom phenology

**Reviewed:** 2026-12-02  
**Purpose:** compact, AI-readable account of the research question, evidence, decisions, and next decision. This is a synthesis, not a replacement for analysis records.

## Current phase (2026-12-03)

`report.tex` now has Section 8, "Phase-wise parameter changes", reporting H46, H55, H57 and H58 with four new figures from `scripts/plot_piecewise_results.py` (`plots/piecewise/`; upload to Overleaf `images/`). The old editorial brief, plan and professor-note draft were deleted at the user's request; the Week 4–5 packaging items are dropped. Section 8.5 now runs the paper's Algorithm 1 on the long Kyoto Aono record (H60): phases depend on smoothing and fit shuffled data equally well; only an 1830s boundary is stable; extrapolating the last phase does not beat a linear trend. Seven figures in `plots/piecewise/` must be uploaded to Overleaf `images/`.

New direction (H61): a pre-specified chill-threshold pilot (`docs/chill_threshold_study_plan.md`) on 17 Somei-yoshino stations. Winter warming delays bloom above a Dec–Jan mean of about 7.5 °C (pooled hinge, 95% interval 5.25–8.0). A hinge term cuts warm-winter holdout RMSE by 1.4–1.9 days at warm stations. The plan's decision rule says to extend to the full network (81 stations), which needs new JMA daily downloads. Full network (H62, 81 stations): the pooled hinge sits at 7.5 °C (95% interval 5.5–8.0); the winter effect is positive at all 22 warm stations and negative at all 20 cold ones; the hinge cuts warm-winter holdout RMSE by 1.0–1.4 days. The result is robust to homogeneity breaks. Not yet in `report.tex`.

## Earlier phase (2026-12-02)

The user reverted the sole report, `docs/report.tex`, to an earlier version and asked for a defensible model ranking with RMSE and $R^2$. The current report now evaluates the JMA March-temperature regression across all 20 weather stations, reports station/taxon-specific in-sample $R^2$, and distinguishes Kyoto prediction, within-station chronology, and leave-one-station-out transfer. Its conclusion is that simple observed-temperature linear regression is the strongest supported model family; the selected temperature window depends on outcome and validation task. The phasewise NLD-inspired experiment remains in the research log but is not in this current report version. User compiles the report in Overleaf with `images/`; compilation and layout remain user-managed and have not been checked after the latest edits.

Since that report snapshot, H55 tested the professor's phasewise-parameter idea directly on the Kyoto record: one- and two-transition logistic ramps may alter the intercept, time trend, and March-temperature slope. They did not improve predictions consistently over the constant-parameter baseline. See `research_log.md` H55 and its script/output tables. `docs/report.tex` remains unchanged.

The teammate's `nld_detailed_report.pdf` has now been reviewed (H56). It motivates a next temperature-coupling comparison, but its reported full-record fit scores do not establish held-out prediction or tipping, and its referenced notebook/CSV outputs are not present for reproduction. See H56 before using any of its quantitative claims.

H57 has now tested temperature-coupled single- and two-phase sigmoid models on species-resolved JMA station data. The temperature anomaly improved those fits over trend-only sigmoids, but the established linear March model remained the stronger median held-out predictor across all three chronological windows. Several sigmoid extrapolations were extreme. See H57 and its script/output tables; the report remains unchanged.

H58 then tested the smoother coefficient-ramp model with nested, species-stratified leave-one-station-out validation. It found only small, inconsistent gains over pooled temperature/latitude baselines. Somei-yoshino results were moderate; the four Ezo/Sargent cohorts transferred poorly and are geographically concentrated. This is not evidence for tipping or a general advantage of phasewise parameters. See H58 and its saved score/prediction tables; the report remains unchanged.

Do not import large external datasets without first giving the user a terminal command to run.
## Read this first

1. This file gives the present state and recommended decision point.
2. [`research_log.md`](research_log.md) is the detailed chronological record and numerical results.
3. [`research_roadmap.md`](research_roadmap.md) contains completed work, guardrails, and candidate next steps.
4. [`data_inventory.md`](data_inventory.md) describes data provenance and derived tables.
5. [`plot_lineage.md`](plot_lineage.md) maps every retained plot to its producer and data source.
6. [`piecewise_review.md`](piecewise_review.md) explains the professor's phase-wise request and critiques the tests.
8. [`claims_ledger.csv`](claims_ledger.csv) traces report claims; [`discrepancies.md`](discrepancies.md) records Week 1 audit results.

Use the log and source tables to verify any number quoted here. Do not assume that a script's presence means its method was adopted or validated.

## Research goal

Study first bloom, full bloom, and bloom duration for Japanese cherry stations, using Kyoto's long historical record and JMA station observations. The scientific aim is to identify the simplest defensible temperature-based response and determine whether it transfers across time and stations. Ultimately, any future-climate model must use observed and validated weather inputs and honest out-of-sample evaluation.

Do not claim an exact biological law, causal temperature effect, tipping point, bifurcation, or limit cycle from current analyses.

## Current evidence

### Phenology and geography

- The JMA/Kaggle station tables cover 102 stations and 1953--2025. Main national comparisons exclude Taiwan cherry, Kurile cherry, and Kutchan where species/observation histories compromise comparability.
- In the common 1961--2010 window, 73 stations labelled “Not stated” have at least 40 valid years; 98.6% show earlier full bloom. The new official JMA join shows every observed year for all 81 no-note stations is regular-target-coded, including all observed years for these 73 stations. This supports the annual Somei-yoshino target class under JMA’s official decade-table rule; it still does not verify the identity or replacement history of each specimen tree.
- Full-bloom advance is robust across several common windows. Neighboring stations share climate and are not independent replicates.
- Duration trends vary by station and temperature window. Geography and temperature associations are exploratory and do not establish causal regional mechanisms.

### Kyoto temperature association

The adopted concise model is the empirical Kyoto JMA relation

\[
D_{Kyoto} = 119.55 - 2.878 T_{March},
\]

where \(D\) is full-bloom day of year and \(T_{March}\) is JMA March mean temperature. Reproduction from the existing join gives 72 station-weather years, intercept 119.5477, slope −2.8777, \(R^2=0.7204\), and a slope 95% interval of [−3.3051, −2.4503] days/°C. This is a one-station empirical response, not a full physiological model.

### Physical-model tests

- The fixed 400 degree-day rule is a transparent rejected baseline: JMA held-out RMSE 7.2938 days versus 4.0473 for a matched linear model.
- Daily-mean chilling/forcing candidates and nonlinear/shared response laws have not shown robust station transfer or consistent superiority to linear baselines. Their chilling variables are proxies, not measured chill portions.
- The observed duration--temperature response changes materially with seasonal window. Shared two-threshold laws are coherent but do not reproduce the regional duration pattern strongly enough to establish a mechanism.

### Weather source validation

- JMA daily mean observations cover 20 stations; a November--May panel and station-year joins support the thermal analyses.
- JMA daily maximum/minimum data are available for 10,078 of 10,080 requested station-months; the two Matsue gaps are outside the modeled pre-bloom windows.
- Open-Meteo extrema have substantial station-varying offsets from JMA. In nested temporal screening, JMA Tmax improved later-period prediction in four stage/fold comparisons; early folds did not show a clear gain. Treat this as period-dependent predictive evidence, not causality.
- Coast distance is not validated, and the project has no Kuroshio/SST index or future-climate projection data.

### Hourly-temperature feasibility (H44)

Three complete JMA hourly pilots were compared with daily-extrema reconstructions: Kyoto 2021--22, Kyoto 2022--23, and Kagoshima 2022--23. Each has 5,088 consecutive records, quality/homogeneity codes 8/1, and 5,040 matched interior hours. Recounted observed 0--7.2 °C chill hours are 1,790, 1,465, and 606. Piecewise-linear hourly RMSE is lower than Linvill in all three pilots, but both methods misestimate chill-hour totals; the direction differs at Kagoshima. This is not validation for cultivar-specific chill portions or a Dynamic Model. Reproduce with [`h44_hourly_reconstruction_check.py`](../scripts/h44_hourly_reconstruction_check.py).

## Exploratory questions closed without positive claims

- Phase-space loops are smoothing-sensitive; climate-adjusted recurrence did not survive multiplicity correction; periodic terms rarely improved held-out predictions. The current evidence does not establish an autonomous limit cycle.
- Kyoto's smooth time-varying temperature-slope model adds no stable held-out benefit over a constant slope. Transition estimates are unstable and do not support a tipping-point claim.

## Data and reproducibility anchors

Primary observations and core derived inputs:

- `data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv`
- `data/JMA-kaggle_dataest/sakura_full_bloom_dates.csv`
- `data/JMA-kaggle_dataest/station_coords_template.csv`
- `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt`
- `data/station_year_phenology.csv`
- `data/jma_sakura_004.csv`, `data/jma_sakura_005.csv` (official annual JMA status/date records; Shift-JIS source encoding)
- `data/station_year_species_audit.csv` (station/year join and label provenance audit)
- `data/jma_daily_nov_may_available.csv`, `data/jma_daily_station_ids.csv`
- `data/jma_daily_extremes.csv`
- `data/openmeteo_daily_nov_may.csv`, `data/openmeteo_multivar_nov_may.csv`
- `data/station_year_weather_jma.csv`, `data/station_year_weather.csv`
- Three hourly pilots: `data/jma_hourly_kyoto_pilot.csv`, `data/jma_hourly_kyoto_2022_23.csv`, `data/jma_hourly_kagoshima_2022_23.csv`

Compact evidence files are listed beside their analyses in `research_log.md` and `data_inventory.md`. Prediction-level rows, bootstrap replicates, and exploratory plot sets are derived outputs, not additional observations. A curation pass keeps primary observations, shared weather inputs, H44 pilots, compact comparison tables, and current report figure inputs active; completed/legacy analysis branches and their auxiliary outputs are in `archive/data/` and `archive/scripts/`. The active tree currently has 90 data files and 53 Python scripts; the archive holds 49 data files and 35 scripts. See `archive/docs/ARCHIVE_INDEX.md` for exact groups and restore instructions before rerunning an archived analysis.

## Current decisions and remaining open items

- The phasewise paper-inspired station analysis is complete as a bounded exploratory comparison; its tanh fit does not improve later-year predictions and is sensitive to steepness bounds. The species-aware transfer study continues separately.
- The Aono/JMA overlap audit is complete: 58 shared years with 13 exact normalized-DOY matches. The overlap prevents treating the records as independent confirmation.
- The saved nested-window output favors March over February–March for the tested Kyoto validation years; details are in `discrepancies.md`. H53 extends station-specific March-only fits to all 20 weather stations: in-sample $R^2$ varies by station, and three chronological holdouts show a stage-dependent comparison with February–March. H54 concludes that simple linear regressions using observed temperature are the best-supported model family. The matched process-model comparison favors station-specific February--March for chronological prediction and pooled February--March plus latitude for LOSO transfer; H53 finds February--March slightly better for first bloom and March better for full bloom in station-specific window tests. No one temperature window wins all stages. See `data/station_march_temperature_model_scores.csv` and H53–H54.
- The annual JMA species/status and decade-table crosswalk is complete for target taxa: combine annual regular/substitute `rm` status with the official decade table’s named alternative species; a blank alternative means Somei-yoshino. This assigns annual target taxa across the panel, subject to specimen identity and station-history caveats.
- H44 is a three-season hourly feasibility result for the main text. Optional Tiers 1–2 remain gated by the Kyoto data volume and validation rules in the brief.
- `report.tex` remains the sole report. The user reopened it on 2026-12-01 for an original phasewise logistic holdout analysis; the user manages Overleaf compilation and the `images/` folder.

## Recommended immediate direction

**Priority now (2026-12-01):** continue the separate species-aware multi-station transfer study. The annual JMA target species are resolved; the active work is to document specimen-tree and observation-site continuity, freeze a defensible transfer cohort, and then run a small prespecified transfer comparison using existing weather data. The report is out of scope for this track and remains untouched.

## Candidate material research after report closure

The repository's post-review recommendation is a **species-aware multi-station transfer study**. The local Kaggle-derived notes specify a species at 21 of 102 stations: 10 Sargent cherry, 9 Taiwan cherry, one Kurile Island cherry, and one time-varying Kutchan note; 81 have no station-level species note. The station-year panel labels 5,913 rows “Not stated” and marks them as a working assumption. Those labels do not encode annual taxon identity.

JMA's official decade historical flowering tables list station-specific alternative species and state that a blank alternative field means Somei-yoshino. All eight decade tables (1953–2026) were parsed and crosschecked: each contains the same 102 stations and consistent alternatives—10 Ezo-yamazakura, 9 Hikan-zakura, 1 Chishima-zakura, and 82 blank/default Somei-yoshino (including Kutchan's separately footnoted exception). Combining this table with each year's `rm` target class resolves the annual JMA target taxon for observed records. `rm=6/7` selects the named alternative; `rm=8/9` selects the standard Somei target. Kutchan is explicitly Ezo through 1994 and Somei from 1995 through 2006. Iwamizawa is a key time-varying case: regular/Somei through 1980, then substitute/Ezo from 1981. This resolves target labels, not exact specimen identity or tree replacement history. The audit now records decade alternative, annual target taxon for both stages, and evidence. Nomenclature crosswalks support Ezo-yamazakura = *Prunus sargentii*, Hikan-zakura = *Cerasus campanulata*, and Chishima-zakura = *Prunus nipponica* var. *kurilensis*.

**Annual-code join progress (2026-11-26):** Retrieved and retained the official [004 flowering CSV](../data/jma_sakura_004.csv) and [005 full-bloom CSV](../data/jma_sakura_005.csv); generated [station-year species audit](../data/station_year_species_audit.csv). The official files contain 102 sites; date-sequence matching assigns all 102 one-to-one to local English station names, and all 12,407 nonmissing local first/full dates match the corresponding JMA values exactly. Yakushima has only two matched dates, so its station crosswalk is low-evidence despite the unique match. In the 1953–2025 panel (7,446 station-years), first-bloom codes are regular 5,179, substitute 1,068, no observation 1,198, and quality-excluded 1; full-bloom codes are regular 5,148, substitute 1,011, and no observation 1,287. All 6,115 station-years with both stage codes have the same exact `rm` value across first and full bloom. JMA's format guide says Sakura flowering codes 3/4 are excluded from statistical use; the one local date with code 4 is Ishigaki Island in 1987. The codebook also warns that before 1988 some nearby observations carry an on-premises code.

The year-specific status plus official decade alternative-species columns resolves annual target taxonomy (though not specimen identity). All observed Taiwan-cherry and Kurile-cherry station-years are coded as substitute; Sargent-labelled stations are also substitute except Iwamizawa, which is coded regular through 1980 and substitute from 1981 onward. This shows the undated station-level Sargent note must not be projected over the full time series. For Kutchan, Kaggle's historical note and JMA's own historical bloom pages agree: Ezo-yamazakura was observed through 1994, then Somei-yoshino from 1995 through 2006. Its first-bloom `rm` status switches from substitute to regular at the same boundary. The decade table supplies each station’s alternative name; the annual `rm` code determines whether that alternative or the regular Somei target applies.

For the existing JMA weather-matched panel (`station_year_weather_jma.csv`), 1,137 station-years per bloom stage are regular-target records and 218 are substitute-target records across 20 stations. Sixteen stations are regular-only, three are substitute-only (Wakkanai, Asahikawa, Urakawa), and Iwamizawa transitions from regular to substitute in 1981. All 218 substitute records in this weather panel have Sargent-cherry station notes, but those notes are station-level rather than date-stamped. Thus the current data can support an initial regular-vs-Ezo/Sargent transfer pilot; they do not support separate Hikan-zakura or Kurile-cherry transfer estimates because those groups lack weather stations in the existing 20-site panel.

This resolves the annual species-target labels and sets up the transfer study. Remaining metadata work is specimen-tree replacement and observation-site history, followed by cohort freeze and a prespecified spatial validation design. See Path C in `Suggestionsnew.txt` and the post-review choice in `gemini_deep_research_handoff.md`.

**Station-history audit update (2026-12-01):** The audit matrix covers all 20 weather-matched stations plus Kutchan, separating target species, sample tree, phenology site/observer, and weather-station site. Focused review confirms Iwamizawa's 1981 species-target transition but not its tree/site history; Kutchan's target change and later municipal observer are documented, while continuity across 1994/1995 remains unresolved. JMA notices show Aomori observations moved from Gappo Park to the office grounds in 2009 (individual-tree continuity unresolved), Asahikawa changed its Ezo sample tree/site from Kaguraoka Park to the office compound in 2020 (five weather-matched years follow), Kobe changed its Somei sample tree in 2023 (two years follow), Nagano replaced its Somei tree within the same compound in 2024 (one year follows), and Osaka has used its current Nishinomaru Garden tree since 1977 (earlier location unresolved). Nara’s weather station moved about 2.4 km on 2017-03-09 before that year’s recorded bloom; sample-tree/weather exposure alignment is unknown. The JMA machine-readable weather-station records are now joined to all 20 station IDs and Japanese names (20/20 match). They list 14 whole-site relocation events at 11 stations in 1953–2024; the per-element JMA status is 2 (series connection), 3 (relocation correction), or 0 (no temperature event) across mean/max/min temperature. Osaka's whole-station move was 1968; the 1993 record is a wind-anemometer move only, not an air-temperature site relocation. This corrects the earlier regional-office-history interpretation. JMA's flags describe statistical continuity handling; whether the downloaded daily series themselves contain relocation adjustments remains unverified. See H47–H52 and `data/jma_weather_station_move_events.csv`, `data/jma_weather_station_history_summary.csv`. Do not drop move years automatically; assess the date relative to bloom and run sensitivity checks, while keeping these events separate from sample-tree breaks. For the initial species-transfer pilot, segment/flag known phenology tree epochs and use JMA temperature status as a weather-series provenance feature. Keep Kutchan outside the weather-matched cohort pending a validated corresponding weather series.

Joining the annual species panel to existing JMA weather gives 1,137 Somei-yoshino station-years at 17 stations and 218 Ezo-yamazakura/Sargent station-years at four stations (per bloom stage). The Ezo stations are at 42.16°–45.42°N; Somei target years span 31.56°–43.21°N. The groups are nearly separated spatially, and Iwamizawa is the only within-site species transition (no contemporaneous overlap). Hikan-zakura and Kurile-cherry stations are absent from the current weather match. This overlap is too weak to estimate a clean species effect; a valid next design should test cross-group prediction as a transfer challenge and avoid causal species interpretation, or first expand weather coverage to create geographic overlap. Summary: `data/species_transfer_overlap_summary.csv`.

SST/Kuroshio remains a secondary covariate or feasibility branch after the species and station-history panel is established. It is not ready for an explanatory claim: the hand-built coastline trace was invalidated, and no station-to-ocean exposure has been validated. JMA's around-Japan daily coastal product uses 0.1° quick analyses and 0.25° reanalyses; some enclosed-bay series begin only in 2016. JMA's global monthly COBE-SST is 1° from 1891 onward, likely too coarse for local coast exposure. JMA's Kuroshio path page provides downloadable data back to 1961, overlapping the phenology record, but the variables and effective sampling still need inspection. See [JMA coastal SST](https://www.data.jma.go.jp/kaiyou/data/db/kaikyo/series/engan/eg_info.html), [JMA global SST](https://www.data.jma.go.jp/tcc/tcc/products/elnino/cobesst/cobe-sst.html), and [JMA Kuroshio path information](https://ds.data.jma.go.jp/kaiyou/data/shindan/b_2/kuroshio_stream/kuroshio_stream.html).

If the ocean branch proceeds, first validate site coordinates/coastline and product coverage, then define a small fixed set of ocean indicators and test whether they add held-out prediction beyond local JMA air temperature. Use chronological and spatial-block/leave-one-station-out validation; stop if coverage or spatial resolution is inadequate or gains fail to replicate. Keep association separate from causal attribution. Future-climate projections should wait for a transferable, externally validated response model; the current Kyoto equation is station-specific.

## Documentation authority and known drift

- `research_log.md`: authoritative detailed results and decisions.
- `research_roadmap.md`: active priorities, though many entries describe completed work.
- `next_chat_handoff.md`: compact continuation notes; some historical sections duplicate older summaries.
- Older `project_summary.md`, `research_architecture_plan.md`, and `project_file_audit.md` are preserved in `archive/docs/`; use this file and the roadmap instead.
- `gemini_deep_research_handoff.md` remains a research note. `report.tex` is the only report; `reportNew.tex` must not be treated as an active draft. Supplied plans/notes and old plotting instructions are preserved in `archive/docs/`; distinguish literature suggestions from project results.
- `docs/state.md` was removed; do not use stale references to it.
