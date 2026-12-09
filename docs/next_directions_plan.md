# What to do next: candidate directions, compared

Written 2026-12-09. This file compares options; it is not a commitment. Each study that is chosen should be pre-registered in the research log before any fitting, as was done for H61–H64.

## Where the project stands

- **Strongest result:** the winter switch (§9). Above a December–January mean of about 6–7.5 °C, warmer winters delay Somei-yoshino bloom. Modelling it improves held-out prediction by 0.8–1.4 days at warm stations, on 81 stations and 5,097 seasons.
- **Settled negatives:** process models, phase-wise and tipping models, and cycles do not beat linear temperature regression (§6–§8, plus H64, which is kept out of the report).
- **Open items the report itself raises:**
  1. Limitations says "Sea-surface temperature and Kuroshio exposure will be added soon in future work". That is a promise we haven't started on.
  2. The §5 explanation for bloom duration (warmth before bloom lengthens it, warmth during bloom shortens it) is a suggestion that hasn't been tested.
  3. Hsu, Yun & Kim (2023) has been read only as an abstract.
- **Data on hand:**
  - daily mean temperature, 1 Nov–31 May, 1952–2023, at 81 stations;
  - first- and full-bloom dates with species audit;
  - the Kyoto 1,200-year record;
  - JMA daily max/min for 20 stations;
  - 3 hourly pilot seasons.

## How the options are judged

Each option is scored on five things:

1. **Question:** does it answer a clear question with a test that could fail?
2. **Data:** is the data already here, or cheap to get?
3. **Plots:** does it produce figures the professor can read at a glance?
4. **Builds:** does it build on the strongest result, or close a promise the report makes?
5. **Risk:** how likely is it to end in nothing usable, or in a claim we can't defend?

## Candidates

### A. Has winter warming started to cancel spring warming at warm stations?

- **Question:** The switch implies that, as winters warm past 6–7.5 °C, the advance of bloom should slow at warm stations and not at cold ones. Has it?
- **Test:**
  - Split each station's bloom trend into a spring-warming part and a winter-warming part, using the fitted hinge model.
  - Compare the warm and cold station groups.
  - Count how many seasons per decade fall above the switch at each station.
- **Quick feasibility look (not a result):**
  - The share of station-winters above 7 °C rose from about 15–17% in the 1950s–60s to about 34–41% after 1990.
  - A crude pooled trend at the 22 warm stations is still −1.3 days per decade after 1988, so a slowdown may not show yet. The study could well come out negative, which would still be worth reporting.
- **Plots:**
  - a map of Japan showing each station's share of winters above the switch, early vs. recent decades;
  - per-station bars of the trend split into its spring and winter parts.
- **Data:** in hand. **Effort:** small to medium. **Risk:** low.

### B. What-if warming: where does bloom stop getting earlier?

- **Question:** Under uniform warming of +1, +2 and +3 °C in winter and spring, which stations still bloom earlier and which bloom later, according to the fitted hinge model?
- **Test:** Apply each shift to each station's observed seasons and predict with M2 (the hinge) and M0 (no switch). Report the predicted change in bloom date and how much the two models disagree.
- **Plots:** a map coloured by the predicted change, and the change against each station's mean winter temperature, which shows where the turnaround happens.
- **Data:** in hand, with no climate-model downloads needed. **Effort:** small.
- **Risk:** medium. Warm stations under +3 °C go beyond the range of observed winters, and uniform warming is a simplification. This has to be framed as a sensitivity map, not a forecast. Earlier project notes say projections should wait for a validated model; the hinge has now passed held-out tests at warm stations, which partly meets that bar.

### C. Test the bloom-duration explanation (§5)

- **Question:** Does warmth in the 30 days before first bloom lengthen the time from first to full bloom, while warmth between first and full bloom shortens it?
- **Test:** For each station, regress duration on those two window temperatures and pool across the 81 stations. Check that the signs agree across stations, and check prediction on held-out years.
- **Plots:** the two slopes for every station on one chart, plus a map.
- **Data:** in hand (daily temperatures run to 31 May). **Effort:** small. **Risk:** low.
- **Value:** it turns a stated suggestion in the report into either a tested result or a correction.

### D. Ocean influence (SST / Kuroshio), the report's promise

- **Question:** Do sea-surface temperature or the Kuroshio path add held-out prediction beyond local air temperature at coastal stations?
- **Data:** new downloads are needed.
  - The JMA Kuroshio path record starts in 1961.
  - Coastal SST products are 0.1–0.25°, and some series start only in 2016.
  - Station distance to the coast is not validated; the earlier coastline trace was wrong.
- **Effort:** medium to large. **Risk:** high. The effect of the ocean on a tree is largely through air temperature, which is already in the model, so a null result is likely.
- **Decision needed either way:** do it, or soften that sentence in Limitations.

### E. A full chill-and-forcing process model (sequential model)

- **Question:** Does a standard sequential model (chill accumulates to a requirement, then forcing accumulates) beat the hinge?
- **Data:** in hand. **Effort:** medium to large.
- **Risk:** medium. An earlier chill/forcing grid showed no benefit when moved to new stations, and parameters in models like this are often poorly identified. The plots would be less intuitive.

### F. Replicate the switch on a second species

- **Question:** Does Hikan-zakura (subtropical Okinawa/Amami) or Ezo-yamazakura show a bend?
- **Data:** daily temperatures for Okinawa and Amami would need a small obsdl download, and the bloom series need checking.
- **Risk:** medium to high. There are few stations, and Ezo stations never have warm winters, so for them no bend is expected and the test has little power.

### G. Always do: read Hsu, Yun & Kim (2023) in full

Not a study. It decides what §9 may claim as new. Needs the user to get the PDF.

## Comparison

| | Question | Data | Plots | Builds | Risk | Effort |
|---|---|---|---|---|---|---|
| A. Winter cancelling spring | clear, can fail | in hand | strong (map) | on §9 | low | S–M |
| B. What-if warming | clear | in hand | strongest | on §9 | medium | S |
| C. Duration test | clear, can fail | in hand | good | closes §5 gap | low | S |
| D. Ocean / Kuroshio | clear | download | moderate | closes promise | high | M–L |
| E. Process model | clear | in hand | weaker | on §9 | medium | M–L |
| F. Second species | clear | small download | moderate | on §9 | medium–high | M |

## Recommendation

1. **First, A and B as one study:** "Is winter warming starting to cancel spring warming, and where would it under further warming?" It builds directly on the one positive result, uses only data in hand, and gives two map figures. A tests the past and B shows the implication, and each is useful even if the other comes out weak.
2. **Then C.** It is small and fixes an untested claim in a section the professor has already read.
3. **Decide on D** after reading Hsu et al.: either a narrow feasibility test (Kuroshio path against held-out residuals at Pacific-coast stations) or softening the promise in Limitations.
4. **Leave E and F** unless A–C raise a question that only they can answer.

## Guardrails (unchanged)

- Pre-register each test, then report held-out results and failures as declared.
- Keep association apart from cause.
- No new data fetching by Claude; the user runs any download.
- New figures go to `plots/` and are added to `report.tex` only when the user asks.
