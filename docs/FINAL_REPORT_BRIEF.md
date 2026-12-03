STANDING BRIEF. Save this verbatim as FINAL_REPORT_BRIEF.md in the docs folder (next to
research_log.md) and re-read it at the start of every session.

GOAL
Finish my university project on Japanese cherry-blossom phenology. The analysis is essentially
done (PROJECT_STATUS.md, research_log.md H1-H46, research_roadmap.md, data_inventory.md). For
the next 4-5 weekly sessions the work is EDITORIAL, not exploratory: produce one final LaTeX
report (start from reportNew.tex) that shows my professor a coherent line of inquiry on an
open-ended brief, not a pile of experiments. He knows the reference paper (Predicting climatic
tipping points, Chaos 2023; PDF in the repo) but has not followed the day-to-day work.

SPINE OF THE REPORT
Question: how have bloom dates in Japan changed, how well does temperature explain them, and
does a simple physical equation beat a plain linear temperature regression?
 1. Kyoto long record: modern advance, and a temperature response with no evidence of drift.
 2. Station network: advance is near-universal; duration is regional and window-dependent.
 3. Adopted equation D = 119.55 - 2.878*T_March (verify against the data), and the mechanistic
    alternatives (degree-day, learned response laws, chill/forcing, moving equilibrium) that
    did not consistently beat it out of sample.
 4. Dynamical-systems ideas from the reference paper (restoring force, phase paths, limit
    cycles, tipping) tested against explicit evidence thresholds and not supported.
 5. Limitations, and what data a next phase would need.
The report must show WHY each step followed from the previous one: a one-page investigation
map (question > test > result > decision > next question) and a short box "Corrections we made
along the way" (circular reconstructed temperatures, wrong station coordinates, Open-Meteo
replaced by JMA observations, in-sample fits replaced by held-out tests).

CURRENT USER PRIORITY (2026-12-01)
The user wants substantive original work applying Professor Janaki Balakrishnan's coauthored
paper, Sunny, Balakrishnan & Kurths (2023), rather than report text describing a teammate's
analysis. Do not mention the teammate's work in the user's report. A new original phasewise
logistic/tanh holdout analysis has been completed and is documented in report.tex and the
paper_nld_tanh_* outputs. Keep the distinction clear between that phasewise equation and the
paper's full CO2 parameter-ramp model; do not claim tipping. Do not use the teammate summary's
station-count results. The species-aware station-history study remains a separate track.
RULES
- No new modelling families or data fetches. After Week 2, no new analysis unless I approve it.
  Reuse existing scripts and CSVs.
- Before creating ANY new script, or moving/deleting any file, ask me first (2-3 line
  justification). Never delete. research_log.md is append-only.
- Do not import large external datasets on the user's behalf. If one is required, give the user
  the exact terminal command to run.
- Every number in the report must trace to a repo CSV/script through the claims ledger. If a
  doc and a CSV disagree, the CSV wins; record it in discrepancies.md.
- No claims of causation, a limit cycle, a tipping point or an exact biological law. Label
  exploratory results as exploratory. Headline weather results use JMA observations;
  reconstructed Kyoto temperature stays out of temperature inference (circular).
- Do not invent references, quotes or assignment wording. Verify citations (read the authors
  from the PDF) or mark them TODO. If this brief conflicts with the repo, tell me instead of
  guessing.
- Keep FINAL_REPORT_PLAN.md current: checklist, decisions made, at most 3 open questions for
  me, first step of the next session. End every session with: done / needs my decision / next.

WEEK 1: AUDIT AND FREEZE (no new analysis)
1. Build claims_ledger.csv (15-25 rows): id, claim, value + CI + n, evidence level
   (confirmatory / exploratory / negative), source CSV + script + plot, H-entry, caveat,
   placement (main / appendix). Cover every result the report will cite.
2. Close cheap open items from existing files: the Aono-JMA overlap (kyoto_aono_jma_overlap.csv
   is in the inventory although the status files call it open); March vs Feb-Mar for the Kyoto
   equation (kyoto_jma_nested_window_cv.csv, kyoto_temperature_robustness.csv); "Not stated" =
   Yoshino (check JMA's published observation guidelines if you have web access, else keep it
   as a stated assumption).
3. Write discrepancies.md. Known so far:
   (a) reportNew.tex says daily-temperature models beat station-specific Feb-Mar regressions
       (2.48 vs 3.59 days, 8 stations), but the later matched 20-station comparison has the
       process laws trailing the linear baseline. Look for the cause in existing score tables
       (station set, bloom stages, thresholds tuned on date error vs accumulated-state
       consistency, baseline definition) and write a half-page explanation. Timebox it; if the
       tables cannot explain it, tell me rather than re-run anything.
   (b) path drift between handoff, inventory, log and the report's images/ paths;
   (c) outputs listed in the inventory (Weeks 1-7) that have no log entry;
   (d) the title promises "Geographic Structure" but the report has no such section.
4. Draft a half-page note I can send my professor: headline claims, proposed outline, 2-3
   questions for him.

WEEK 2: FIGURES AND TABLES (existing scripts only)
Include every verified figure and table that adds useful evidence or context. There is no numerical cap. Each caption states what the item shows, its sample size where applicable, the data source, and its main takeaway; each generated figure gets a row in plot_lineage.md. Keep figures readable at print size, label axes with units, and remove only genuine redundancy.
 F1 station map (20 weather stations marked)
 F2 Kyoto long record with period trends
 F3 Kyoto DOY vs March temperature (JMA fit with CI/prediction band, held-out RMSE noted)
 F4 national full-bloom trends with window robustness
 F5 duration vs latitude, and duration-temperature slopes by window
 F6 held-out RMSE across model classes, like-for-like only (chronological and
    leave-one-station-out; state station set and baseline in the caption)
 F7 one composite of the dynamics negatives (smoothing sensitivity, Holm-corrected period
    scan, periodic-term holdout)
 F8 the investigation map
Tables: data sources and sample sizes; model comparison; findings vs the four questions with
evidence strength. Put supplementary detail in appendices when that improves the main narrative; do not omit verified useful evidence to meet a figure or table count. If a figure needs a script change,
propose the smallest one and ask first.

WEEK 3: EXPAND THE REPORT (reportNew.tex, the active report)
Aim for a main text a busy professor can read in about 20 minutes (10-14 pages with figures).
 - Abstract (200 words max).
 - 1 Assignment and how we interpreted it; the four questions; the evidence standard
   (held-out validation, no circularity, multiplicity and dependence control, association is
   not causation).
 - 2 Data and quality checks (restore the commented-out block and update it).
 - 3 Kyoto (the Aono-temperature and JMA slopes appear to agree within their intervals but
   share years, so they are not independent confirmations; verify).
 - 4 Station network and geography.
 - 5 The adopted equation (empirical, not a full biological law) and its mechanistic
   alternatives.
 - 6 Dynamical-systems tests: 2 pages max; relation to the reference paper; state the
   evidence threshold from H35.
 - 7 Discussion, limitations, future work (hourly observations, cultivar metadata, SST/
   Kuroshio; none done).
 - 8 Conclusion; References.
Write each negative result as "tested X against threshold Y; found Z". Retitle so it matches
the content. Compile with no missing figures and no "??" references.

WEEK 4: APPENDICES, REPRODUCIBILITY, VERIFICATION
1. Appendices: hypothesis ledger (H1-H46: question, test, result, decision, where used); extra
   figures; clearly labelled exploratory extensions (JMA Tmax, distribution features, hourly
   pilot).
2. README_REPRODUCE.md: environment, script order, the command behind each main figure/table.
   Check that every path cited in the report exists. Add log entries only to summarise existing
   outputs that are missing from the log; point PROJECT_STATUS.md to the final report and the
   ledger.
3. Verification pass, in a fresh context if your tooling allows: for every number in the PDF,
   confirm its ledger row; list sentences stronger than their evidence and fix them.

WEEK 5 (if needed): PROFESSOR PACKAGE
One-page executive summary, 8-10 slide outline, my list of questions for the professor; tag
the repo version.

Start with Week 1. Ask me any blocking questions before you edit files.

ADDENDUM: HOURLY JMA DATA. Append to FINAL_REPORT_BRIEF.md. Where it conflicts with the earlier
"no new analysis after Week 2" rule, this addendum wins for Tiers 1-2 only. The report must be
complete and coherent without Tiers 1-2.

BACKGROUND
I downloaded hourly temperature for Kyoto (2021-22, 2022-23) and Kagoshima (2022-23) from JMA's
past-weather download tool (data.jma.go.jp/risk/obsdl). H44 compares daily-extrema
reconstructions with these observed hours. Three seasons cannot support bloom-date modelling
(2 Kyoto bloom dates, 1 Kagoshima) or cultivar chill thresholds.

TIER 0 (always; no new analysis)
- Promote H44 from the appendix to the main text as one short subsection, "What daily
  temperatures cannot resolve" (in the mechanistic-alternatives section or the limitations).
  One table: observed chill hours vs Linvill vs piecewise-linear, plus hourly bias/MAE/RMSE,
  for the three seasons. Say plainly: the reconstructions fit hourly temperature well yet
  misstate chill-hour totals (and the direction differs at Kagoshima), so chill portions or a
  Dynamic Model cannot be built from the daily archive; a next phase needs observed hourly data
  and cultivar metadata. Do not fit any chill threshold to these three seasons.
- Record provenance in data_inventory.md for every hourly file: station and block number,
  element, period, download date, options used (quality information and homogeneity numbers
  included; all-numeric CSV). Credit JMA as the data source in the report.

TIER 1-2 (OPTIONAL; Kyoto only; gated)
Gate G1, my job: I check in the JMA tool how far back Kyoto hourly temperature goes, then
 download the Nov 1 - May 31 window for as many seasons as the data-volume bar allows (period
 option "specific period across multiple years", if offered for hourly values). I save each
 search as param.json and add it to the repo. Tiers 1-2 start only if at least 25 seasons are
 present and pass the checks below.
Gate G2: Tier 1 done by the end of Week 2, Tier 2 by the end of Week 3 (Week 5 as buffer);
otherwise they move to the appendix / future work. The editorial plan has priority.

Checks on every new file, before any analysis: consecutive hourly records, no duplicate
timestamps, the same hour-24 convention as H44, quality codes, homogeneity numbers. Do NOT
pool across a change in homogeneity number without telling me. Apply the same 95% Nov-May
coverage rule as the daily baseline. Regression test: the new files must reproduce the H44
observed chill-hour totals for 2021-22 (1,790) and 2022-23 (1,465); if not, stop and tell me.

TIER 1: extend H44 across all seasons (reuse scripts/h44_hourly_reconstruction_check.py; ask
before changing it). Report the distribution of reconstruction error per season (hourly RMSE,
chill-hour total error) and whether it drifts over time. One table or figure. Add Kagoshima only
if its download is just as easy, since the error direction differed there.

TIER 2: one prespecified bloom-date test, three models only:
 M0  the adopted March-mean regression, refit on the same years;
 M1  degree-hour accumulation from OBSERVED hourly temperature;
 M2  the same accumulation from DAILY Tmax/Tmin via the piecewise-linear reconstruction, so
     M1 vs M2 isolates temporal resolution.
Reuse the start-date and base-temperature grids and the fold-internal selection of the existing
daily degree-day runs; estimate the threshold from training years only. Expanding-window
chronological holdout (at least 15 training years); RMSE in days; paired block-bootstrap
intervals for M1-M0 and M1-M2, as in H43. No retuning after seeing test results. Chilling is out
of scope (no chill portions, no Dynamic Model). Report whatever comes out as an exploratory,
single-station extension: ledger rows, a log entry (H45), and no claims of cultivar thresholds,
transfer to other stations, or causation.
