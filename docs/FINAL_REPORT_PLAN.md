# Final report plan

**Updated:** 2026-12-01
**Authority:** `FINAL_REPORT_BRIEF.md`; Week 1 audit in `discrepancies.md`; cited-result trace in `claims_ledger.csv`.

## Goal and editorial decisions

- `report.tex` is the sole authoritative report for this project. Compile it in Overleaf, where the user maintains the `images/` directory. `reportNew.tex` is obsolete. A coauthored `dynamical_analysis_report_v2.tex` remains as an older, non-authoritative source draft; it was not edited or moved.
- Center the report on historical Kyoto change, the observed-temperature relationship, the near-universal station advance, regional/window-dependent duration, and whether mechanistic or dynamical models improve held-out prediction.
- Keep the Kyoto March equation empirical. Keep the H34 eight-station gain exploratory and in the appendix; use the later matched 20-station comparison for the main process-model table.
- Promote H44 to a short main-text subsection, **“What daily temperatures cannot resolve,”** with a three-season table. State that good hourly temperature fit did not preserve chill-hour totals, and that chill portions/Dynamic Model calculations need observed hourly series and cultivar information. Do not fit chill thresholds to the three pilots.
- Keep optional hourly Tiers 1–2 out of the report unless the user supplies at least 25 qualifying Kyoto seasons and the validation gates pass. The report must stand without them.
- Preserve no-causation, no-limit-cycle, no-tipping-point, and no-exact-biological-law guardrails.

## Week 1 — audit and freeze: complete

- [x] Save the standing brief and hourly addendum verbatim in `FINAL_REPORT_BRIEF.md`.
- [x] Create a 28-row claims ledger covering the planned report claims, evidence level, source files, script/plot lineage, H-entry, caveat, and placement.
- [x] Resolve the Aono/JMA overlap count (58 shared years, 13 exact normalized-date matches).
- [x] Verify the JMA Kyoto March equation against the existing 72-row joined table and compare March with February–March using saved nested predictions.
- [x] Check JMA species guidance; retain “Not stated = Yoshino group” only as a working assumption.
- [x] Explain the H34 versus later 20-station comparison and record path/title/content discrepancies.
- [x] Draft the professor note.
- [x] Record H44 file provenance in `data_inventory.md`; note that no separate parameter JSON was saved for the existing exports.

## Week 2 — figures, tables, and captions: complete

There is no figure or table count limit. Keep each item useful and verified; captions state what is shown, sample size where relevant, source, and takeaway. Preserve the active report’s Overleaf `images/` paths and record local paths in `plot_lineage.md`.

| Planned item | Selected evidence / status | Caption or assembly note |
|---|---|---|
| F1. Map of 20 JMA weather stations | `plots/jma_weather_station_map.png`; generated and reviewed, all 20 station IDs matched coordinates. | **20 JMA weather stations** used for daily-weather analyses, located from the station-ID list and coordinate template. The sites span Japan from Kagoshima to Wakkanai; this is a longitude/latitude location plot without a coastline basemap. |
| F2. Kyoto long record and period trends | `plots/doy_trends_split.png`; selected over the early exploratory DOY scatter because it shows the rolling history and separate pre/post-1850 summaries. | **785 valid historical Kyoto bloom dates** from Aono's record, joined to the available temperature table by the existing analysis; annual points, 30-year rolling mean, and descriptive pre/post-1850 trends. The modern advance is clear, but 1850 is a chosen descriptive split, not an estimated breakpoint; the rolling curve interpolates gaps. Source: `data/kyoto2010flower.txt`, `data/kyoto2010temp.txt`. |
| F3. Kyoto full bloom vs observed March temperature, JMA fit | `plots/kyoto_jma_march_fit.png`; generated and reviewed from saved JMA data. n=72; slope −2.88 days/°C (95% CI −3.31 to −2.45), R²=0.72; nested March RMSE 2.52 days over 47 holdouts. | Kyoto full-bloom DOY versus JMA March mean temperature (72 eligible years); line and 95% mean-fit CI show the OLS association, while nested chronological March predictions have RMSE 2.52 days (47 holdouts). Sources: JMA station-year table and saved nested-prediction table. |
| F4. National full-bloom trends with window robustness | The common-window result is reported in text/table; `plots/histogram_full_trends.png` is retained as a broader supplementary distribution. | The formal result is 73 stations in 1961–2010, with 98.6% negative slopes and median −1.27 days/decade. The histogram instead has 90 stations with ≥15 dates (80 “Not stated”, 10 Sargent-labelled); do not use it as a visualization of the common-window estimate. |
| F5. Duration geography and seasonal-window sensitivity | `plots/latitude_regressions.png` for station geography; summarize the saved window slopes in the findings table. | Latitude figure uses 73 eligible “Not stated” stations in 1961–2010 and shows duration trend becoming more negative with latitude. The JMA duration–temperature window comparison uses 19 stations: first-to-full median year-adjusted slope about −0.23 to −0.24 days/°C, versus last-30-day window near zero (−0.046 to −0.003). These are observational associations, not causal exposures. |
| F6. Held-out RMSE across model classes | `plots/matched_model_rmse.png`; generated and reviewed from saved scores, with chronology and LOSO separated by stage. | Median test RMSE across matched station/fold score rows from **20 stations**, shown by bloom stage and validation design. Chronology baseline is station-specific Feb–Mar; LOSO baseline is pooled Feb–Mar plus latitude. Under LOSO, degree-day RMSE is 16.33/16.89 days (first/full) versus baseline 4.46/4.90; outcomes differ among process laws. Source: `shared_two_threshold_scores.csv`. |
| F7. Dynamics negatives | Assemble one LaTeX composite from `plots/phase_space_smoothing_sensitivity/kyoto_sensitivity.png`, `.../wakkanai_sensitivity.png`, `plots/climate_adjusted_recurrence_summary.png`, and an 8-pair summary from `archive/data/recurrence_model_holdout_scores.csv`. | Panel A: smoothing-sensitive phase paths for Kyoto and Wakkanai (n=73 and n=66/64 by stage). Panel B: 40 station-stage period scans; none survives Holm correction. Panel C: the four-station periodic holdout comparison; periodic terms improve 1/8 pairs (median RMSE 4.82 vs 4.20 days for selected-period vs temperature-only). Conclude only that the chosen tests do not establish robust cycles or predictive benefit. |
| F8. Investigation map | Added as Table `tab:investigation-map` in `report.tex`. | Four project questions flow through tests, results, decisions, and next questions: Kyoto change → network geography → temperature/process models → dynamical claims. This is synthesis, not an additional result. |

**Table plan:** T1 data sources and sample sizes, T2 matched model comparison and H44 hourly/chill-hour metrics, and T3 findings against the four questions with evidence strength are included in `report.tex`. No arbitrary figure/table maximum applies.

## Week 3 — main text

- [x] Keep one report file only; the user confirmed `report.tex` is authoritative on 2026-11-25.
- [x] Condense and update the data/quality section, with JMA source credit, sample counts, missing Nara months, and species caveat.
- [x] Add and expand the station-network/geography section, including spatial uncertainty and seasonal-window duration results.
- [x] Present observed-temperature Aono estimate and adopted JMA Kyoto equation separately; explain the 58-year overlap and 13 exact matches.
- [x] Present matched model comparisons; describe H34 only as an earlier eight-station first-bloom pilot.
- [x] Add H44 main-text subsection and three-season table.
- [x] Add explicit assignment interpretation/evidence standard, corrections note, and conclusion; remove the references section at the user’s request.
- [x] Keep dynamics claims bounded by the test, sample, multiplicity adjustment and H35 evidence threshold; add selected diagnostic panels to the appendix.
- [x] Check the reference-paper, Aono, Linvill and JMA source metadata; disclose incomplete upstream metadata for the supplied modern phenology tables. The user has asked to omit the bibliography section for now; retain source attributions in the text.
- [x, revised 2026-12-01] After the user rejected a section describing teammate work, fit the paper's phasewise logistic/tanh solution to 74 species-filtered stations per stage with a chronological holdout. Report the original result and bound sensitivity; do not mention teammate analysis or use its station counts. Outputs: `data/paper_nld_tanh_holdout_scores.csv`, `data/paper_nld_tanh_holdout_summary.csv`, and `data/paper_nld_tanh_cap_sensitivity.csv`. Full CO2 parameter-ramp tipping mechanism is not tested. User manages Overleaf compilation/layout.

## Week 4 — appendices and reproducibility

- [ ] Add a hypothesis ledger appendix for H1–H44 with decision and report location (the 28-row claims ledger is the shorter report-claim trace, not a full H-index).
- [ ] Add `README_REPRODUCE.md` with environment and commands for retained tables/figures.
- [ ] Reconcile only retained outputs in `data_inventory.md` that are used in the report; avoid adding log entries for unused intermediate tables.
- [x] Audit the main report's cited numerical claims against the 28-row ledger and source summaries; correct the 19/20 duration-window count mismatch and overly strong transition language.
- [x] Update `PROJECT_STATUS.md` with the audit and next research direction.

## Week 5, if needed — professor package

- [ ] One-page executive summary.
- [ ] 8–10 slide outline.
- [ ] Final list of questions for the professor and repository version tag.

## Figure generation status

Historical note: the previous expanded `reportNew.tex` plan described a 17-figure draft and is no longer active. The current `report.tex` has 7 figure environments, 6 tables, and 9 image references. It uses the user's Overleaf `images/` folder; do not use the old image-count/path audit as proof that it compiles.

## Historical report state at freeze (2026-11-25; superseded by user freeze on 2026-11-26)

The planned analyses are complete through H44. Optional hourly Tiers 1–2 have not started because the user's 25-season data gate has not been met. No additional modeling or data fetch is authorized during report finalization. The user has confirmed `report.tex` is the only report and compiles it in Overleaf with an `images/` folder.

At the user's 2026-11-26 freeze, `report.tex` was the sole report and the user managed compilation in Overleaf. The current `report.tex` contains the principal Kyoto, network, dynamics, shared-model, and H44 results. The desk audit had been applied: the duration-window count is 19; stale “previous report” wording is removed; the 400-degree-day holdout error is stated; the transition conclusion is bounded by the H43 result; the SST/Kuroshio sentence is future and conditional; the Yoshino-group caveat is restored; and the assignment/evidence framing, investigation map, corrections box, station map, data-source table, and findings table are included. The following were open at the historical freeze and are not active tasks now:

1. Compile and visually inspect the current report in Overleaf, including all nine image references and the new investigation-map table; check for layout, font-size, and missing-image issues.
2. Keep the bibliography omitted, following the previously recorded user preference. Preserve clear source attributions in the text and do not add unverified bibliographic details.
3. Consider whether the 90-station supplementary histogram belongs in this shorter report; its caption now distinguishes it from the 73-station common-window analysis.

The numerical claims were checked against the existing 28-row ledger and source summaries. Main values checked include the Kyoto trends and temperature fits, overlap counts, station trend shares, duration intervals, recurrence counts/scores, the 20-station shared-model table, and three-season H44 values. The one mismatch (19 versus 20 duration-window stations) is corrected in `report.tex`. No new analysis or data fetch was performed during the report audit.

After report closure, follow the repository's post-review recommendation: make the next material study a separate species-aware multi-station transfer project. Treat SST/Kuroshio as a secondary covariate or feasibility branch, since species identity and station transfer are more fundamental unresolved issues and coastal exposure has not been validated. See `PROJECT_STATUS.md` for the comparison and staged research design.

## Current priority after report revision

The report now contains an original phasewise logistic holdout analysis, with no teammate work attributed. The user will compile and inspect it in Overleaf. Next, resume the species-aware station-history audit below; consider a two-regime model only after a prespecified design review.

## Separate follow-on study — species-aware multi-station transfer

**Status (2026-12-01):** Official annual-code join and station-specific decade-table taxon crosswalk are complete in `data/station_year_species_audit.csv`. Annual JMA target labels are resolved for observed years; specimen-tree identity/replacement and site histories remain open. The user separately authorized a report section with the original phasewise logistic test; this does not change the species-study data gate.

### Research question

After separating JMA-standard target years from substitute-species years and documenting specimen/site changes, do phenology response models transfer to unseen stations better within comparable taxonomic groups? Keep first bloom, full bloom, and duration separate. Compare against a prespecified local-air-temperature baseline with chronological and leave-one-station-out/spatial-block validation.

### Species-label resolution rules

- Preserve source label and provenance; never overwrite “Not stated” with a guessed taxon.
- Join official JMA flowering/full-bloom cumulative files (`004.csv`/`005.csv`) to the Kaggle station-year data using the JMA station code and year. Store the annual `rm` code and its components as separate fields: regular vs substitute target, and within-premises vs nearby observation. The annual `rm` code gives regular/substitute and location classes; the decade table supplies the alternative name.
- Use the official JMA decade table’s station-specific alternative column together with annual `rm`: regular status maps to the standard Somei-yoshino target; substitute status maps to that station’s named alternative. A blank alternative means Somei-yoshino. Treat this as the annual JMA target taxon, not proof of specimen identity.
- If a decade alternative or annual status is absent/ambiguous, retain an unresolved taxon label. Keep missing/non-observation years, station relocations, and specimen-tree replacement dates as separate metadata, not as species changes.
- Preliminary crosswalk support exists for the three fixed regional labels: Hokkaido forestry identifies Ezo-yamazakura/Ooyamazakura as *Prunus sargentii* (Sargent cherry); JMA's guideline says Hikan-zakura is also called Kanhizakura, and the Forestry and Forest Products Research Institute gives Kanhizakura as *Cerasus campanulata*; Kew accepts *Prunus nipponica* var. *kurilensis* and lists the Kaggle *Cerasus nipponica* var. *kurilensis* name among its synonyms. Treat these as nomenclatural crosswalks, not proof that every annual JMA observation at those stations used that taxon. Preserve original labels and source/crosswalk fields.
- [x] **Resolve Kutchan's dated transition:** JMA's historical first-bloom and full-bloom tables explicitly say Kutchan observed Ezo-yamazakura through 1994 and Somei-yoshino from 1995–2006. The annual `rm` codes match this transition (substitute through 1994, regular in every observed 1995–2006 year). After 2006 remains undocumented in the supplied series; do not extrapolate.

### Staged work and gates

1. [x] **Obtain and inventory official data:** saved JMA 004/005 files as `data/jma_sakura_004.csv` and `data/jma_sakura_005.csv`. JMA specifies Shift-JIS and a series beginning in 1953; the supplied CSVs extend through 2032, but this project join is restricted to the local 1953–2025 panel. Station IDs were matched by paired first/full date fingerprints: all 102 sites map one-to-one, and all 12,407 populated local stage/year dates exactly match JMA. Yakushima's match uses only one date per stage and is flagged low-confidence.
2. [x] **Build an initial label evidence table:** `data/station_year_species_audit.csv` has one row per 102×73 station-year and keeps first/full `rm`, dates, status class, location class, source note, assumption flag, and a provenance caveat. On station-years with both stage codes, all 6,115 exact `rm` codes agree. One flowering record (Ishigaki Island, 1987; code 4) is marked quality-excluded per JMA's format guide; do not treat it as a missing-year observation. The table now contains annual JMA target taxa; it does not contain specimen-tree replacement histories or establish specimen identity.
3. [x] **Resolve annual target taxa:** parsed all eight official JMA decade flowering tables. Each covers all 102 stations and gives consistent alternative labels (10 Ezo-yamazakura, 9 Hikan-zakura, 1 Chishima-zakura; blank/default Somei-yoshino at the rest, including Kutchan’s dated footnote). Joined these alternatives to annual `rm` status; Kutchan’s explicit Ezo-through-1994 / Somei-1995–2006 interval is applied. Nomenclature crosswalks are documented separately. This resolves JMA target labels but not specimen identity.
4. [x] **Audit initial station/weather support:** the existing JMA daily panel has 20 weather stations and 1,355 matched station-years (1953–2024). The species join classifies 1,137 as regular-target and 218 as substitute-target per stage: 16 regular-only stations, three substitute-only (Wakkanai, Asahikawa, Urakawa), and one transitioning station (Iwamizawa, regular through 1980, substitute from 1981). Every substitute-class station-year in this weather panel has a Sargent-cherry station note. Hikan-zakura and Kurile-cherry transfer cannot be evaluated with this weather panel. Keep meteorological station coordinates separate from the observation-tree location.
5. **Freeze the analysis cohort before fitting:** define eligible taxa, years, minimum coverage, substitute handling, and exclusions. Compare cohort membership and missingness so metadata exclusions cannot silently select favorable stations.
6. **Model only after the label gate:** prespecify a local-temperature baseline and one or two biologically motivated candidates; use chronological within-station evaluation plus leave-one-station-out and geographic-block tests. Tune all parameters within training folds. Report station-level scores and uncertainty, not only pooled means.
7. **Decision gate:** proceed to model comparison only if enough stations and years have defensible labels and weather overlap. If not, the publishable result of this phase is a documented metadata-coverage audit and a revised, narrower study design.

### Current findings and next action

The annual code categories and official decade alternatives are now directly joined. The audit assigns target taxa to every observed station-year: regular target is Somei-yoshino; substitute target uses the named station alternative; Kutchan’s dated note is applied explicitly. This does not establish that the monitored tree remained the same individual/specimen. In the local 1953–2025 panel, first-bloom `rm` values classify 5,179 rows as regular, 1,068 as substitute, 1,198 as no observation, and 1 as quality-excluded; full-bloom rows classify 5,148 regular, 1,011 substitute, and 1,287 no observation. All 81 stations with no Kaggle species note are regular-target-coded for every observed year; the same is true for all observed years in the report's 73-station 1961–2010 cohort. JMA's decade-table blank/default rule directly supports Somei-yoshino as the annual target for those regular-coded years, but the table does not verify the specimen tree. A code of 6/7 means substitute on-premises/nearby; 8/9 means regular on-premises/nearby. Some nearby observations before 1988 can carry an on-premises code. JMA's format guide also says Sakura flowering codes 3/4 are excluded from statistical use.

Species-note consistency is informative but not conclusive. All observed Taiwan-cherry and Kurile-cherry station-years have substitute status. Nine of the ten Sargent-noted stations are substitute-coded whenever observed; Iwamizawa is regular through 1980 and substitute from 1981, showing that station-level notes cannot be applied unchanged to every historical year. JMA's historical flowering and full-bloom tables independently specify Kutchan's Ezo-yamazakura-to-Somei-yoshino switch (1994/1995 boundary), and the annual codes match it: 41 observed first-bloom years through 1994 are substitute-coded, while all 12 observed years in 1995–2006 are regular-coded. The decade alternative column names the substitute target for all stations; `rm` alone is insufficient, but the combined crosswalk resolves the annual target name. Sources: [JMA FAQ](https://www.data.jma.go.jp/sakura/data/faq.html), [JMA historical flowering table, 1991–2000](https://www.data.jma.go.jp/sakura/data/sakura003_04.html), [JMA historical full-bloom table, 1981–1990](https://www.data.jma.go.jp/sakura/data/sakura004_03.html), [JMA CSV format guide](https://www.data.jma.go.jp/sakura/data/ruinenchi/format_ruinenchi.pdf), [Hokkaido Forestry Research Institute species page](https://www.hro.or.jp/forest/research/fpri/koho/default/doumoku-index/sakura.html), [Japan Forestry and Forest Products Research Institute Kanhizakura page](https://www.ffpri.go.jp/kys/business/jumokuen/jumoku/zukan/kanhizakura.html), and [Kew POWO Kurile-cherry taxon page](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77252220-1).

**Next:** search JMA regional archives and historical station documents for specimen-tree/replacement and observation-site histories of the 20 weather stations, starting with Iwamizawa’s 1981 target-class change and Kutchan’s 1994/1995 transition. Use the resolved annual target labels as the year index. Then freeze the initial Somei-vs-Ezo cohort and decide whether the existing 20-station panel supports a bounded pilot or requires broader daily weather. Do not add a model comparison yet.
