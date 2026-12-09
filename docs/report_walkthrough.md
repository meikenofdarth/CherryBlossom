# Report walkthrough: what each section says and how to explain it

This walkthrough follows `CherryBlossomDec_3.pdf` / `docs/report.tex` (18 pages). For each section it gives:

- what we did;
- the key numbers;
- what they mean in plain words;
- likely questions, with short answers.

Figure and table numbers match the PDF. The last section lists what changed since the interim report (14 November).

---

## The two-minute version

1. **Bloom is getting earlier.**
   - Kyoto's 1,200-year record is flat until about 1850, then advances by about 7.5 days per century.
   - Since 1961, full bloom moved earlier at 98.6% of modern stations.
2. **Spring temperature explains most of it.** In Kyoto, a 1 °C warmer March means full bloom about 2.9 days earlier. A plain regression on March temperature predicts held-out years to within about 2.5 days.
3. **More complicated models did not predict better.**
   - Thermal-sum models, dynamical models, cycle models and the professor's phase-wise parameter model (Sunny et al. 2023) all failed to beat simple temperature regression on held-out data.
   - We found no cycles, no limit cycle and no tipping point.
4. **The one thing that did help is a bend in the effect of winter temperature.**
   - Where winters are cold, a warmer winter makes bloom earlier.
   - Where winters are warm (above about 6–7.5 °C in December–January), a warmer winter makes bloom *later*, because the trees do not get enough winter chill.
   - Modelling this bend improves predictions after the warmest winters by 0.8–1.4 days.
   - The same idea as the professor's: parameters that change between pieces. Here the pieces are winter-temperature ranges, not time periods.

---

## Terms you may need to define

| Term | Meaning |
|---|---|
| DOY | Day of year (1 Jan = 1). Bloom date is measured as DOY, on a 365-day scale. |
| First bloom / full bloom | JMA records the date the first flowers open on the sample tree (first bloom) and when about 80% are open (full bloom). |
| Somei-yoshino | The standard cherry cultivar JMA observes in most of Japan. In Hokkaido, Ezo-yamazakura (Sargent cherry) is used instead; Okinawa uses Taiwan cherry (Hikan-zakura). |
| Held-out / out-of-sample | Data the model never saw while being fitted. Scoring on held-out data shows whether a model *predicts*, not just whether it *fits*. |
| Chronological test | Train on earlier years, predict later years. |
| LOSO | Leave-one-station-out: fit on all stations except one, predict that one. Tests whether a model transfers to a new place. |
| RMSE | Root-mean-square error, in days: the typical size of a prediction error. Lower is better. |
| Predictive R² | 1 − (squared prediction error ÷ variation of the held-out dates around their own mean). 1 is perfect, 0 is no better than guessing the test-period average, and negative is worse than that. |
| In-sample R² | The same quantity, measured on the data the model was fitted to. It always looks better than predictive R². |
| AICc | A score that rewards fit but penalises extra parameters; used to choose how many phases a model gets. |
| Bootstrap | Resample stations with replacement many times (here 2,000) and refit, to get an uncertainty interval. |
| Holm correction | When you run many tests (here 40), some will look "significant" by chance. Holm tightens the threshold to account for this. |
| Degree-days / GDD | Sum of daily temperature above a base (for example 0 °C or 5 °C). A common model says bloom happens when this sum reaches a fixed amount. |
| Chill | Time spent at cool temperatures (classically 0–7.2 °C). Trees need enough chill in winter before spring warmth can trigger bloom. |
| Homogeneity break | A point where a weather station moved or changed instruments, so temperatures before and after are not exactly comparable. |

---

## Abstract (page 1)

**What it says:** a one-paragraph version of the whole report:

- Kyoto advanced after 1850, and the station network advanced too.
- Duration (first to full bloom) changes differently by region.
- Thermal models did not beat simple regression.
- The phase-wise approach of Sunny et al. (2023) did not improve predictions.
- No cycles were found.
- Winter temperature has an effect that changes sign: advancing bloom in cold places and delaying it in warm places. The switch is at about 6–7.5 °C, and modelling it improves warm-winter predictions by 0.8–1.4 days.

**How to say it:** "Spring warmth drives bloom timing, simple regressions on it are hard to beat, and the one improvement we found comes from winter chill."

---

## 1. Introduction

**What it says:** We compare the long Kyoto record (Aono and Kazui, 2008) with modern station observations. We ask four questions:

1. How did Kyoto change historically?
2. Is warmer spring linked to earlier bloom?
3. Are changes similar across Japan, and how does bloom duration vary?
4. Do thermal-sum or dynamical models predict better than simple statistical baselines?

The assignment was open-ended. I framed it as two linked questions:

- How does temperature relate to bloom timing?
- Do mechanistic models predict better than a regression?

**Key principle:** wherever possible, models are judged on **held-out** years and stations, not on how well they fit.

**Likely question:** *Why insist on held-out data?*
A flexible model can fit past data almost perfectly and still predict badly. Several models in this report do exactly that.

---

## 2. Data and study design

**Data:**

- **Kyoto (Aono):** 785 full-bloom dates from about 812 CE.
  - These come from historical documents (diaries, court records).
  - They are reconstructions, and earlier centuries have gaps.
- **Modern stations:** 102 stations, 1953–2025, 7,446 station-years.
- **Weather:** JMA daily temperature for 20 stations, from Kagoshima (south) to Wakkanai (north), 1953–2024. Some hourly data as well.
- **Section 9 only:** daily mean temperature (November–May) for 64 more Somei-yoshino stations, downloaded by hand from the same JMA tool.

**Cleaning:**

- Missing stages were not filled in.
- Dates were put on a 365-day scale.
- Duration = full bloom date − first bloom date.
- Excluded:
  - Taiwan and Kurile cherry, which are different species;
  - stations with a documented species change, such as Kutchan.

**Likely question:** *Why does species matter?*
Different cherries need different amounts of chill and warmth. Mixing them would mix different responses.

---

## 3. How we tested the models

**What it says:**

- **Trends:** for each station, the slope of bloom date over time, compared across overlapping windows.
- **Kyoto:** full bloom against observed JMA March temperature.
  - An *expanding-window* test chooses the temperature window using training years only, then predicts the next year.
  - This is repeated for 47 test years.
  - Reconstructed pre-instrument temperatures are not used as evidence, because they were partly reconstructed *from* bloom dates. Using them would be circular.
- **Thermal models:** all use the same stations and test folds.
  - Chronological tests: predict later years.
  - LOSO tests: predict a station the model never saw.
  - Baselines: a station-specific regression for chronological tests; pooled temperature plus latitude for LOSO.
- **Metrics:** RMSE is the main score. Predictive R² is computed *within* each held-out station or fold and summarised by the median, so differences between cities' average dates do not inflate it.
- **Cycle checks:** smoothing sensitivity, a period scan corrected for 40 tests, and later-year predictions using periods chosen on training data.

**Likely question:** *Why not pool R² across stations?*
Stations differ by weeks in mean bloom date. Pooling would make any model look good just by knowing which city is which.

---

## 4. Kyoto: historical change and temperature association

### 4.1 Historical trend (Figure 1)

A piecewise linear fit splits the record at 1850:

| Period | Trend (days per century) | 95% interval |
|---|---|---|
| Before 1850 | +0.31 | [+0.12, +0.50] |
| After 1850 | −7.53 | [−9.16, −5.89] |

Before 1850 there is a slight drift towards later bloom. After 1850 bloom advances strongly.

The 1850 split was chosen **descriptively**. It was not estimated as a formal change point. Section 8.5 later finds the stable change in the 1830s, which is close.

### 4.2 March temperature (Figure 2, Eq. 1)

- **Aono record:** 118 years have both bloom date and observed temperature. Sensitivity is about −2.99 days/°C, with R² = 0.66.
- **Aono vs JMA dates:** in the 58 years where the two Kyoto records overlap, only 13 dates match exactly. The two records define "full bloom" differently, so they are not independent confirmations.
- **Main model (JMA Kyoto, 72 years):** **D = 119.55 − 2.878 × T_March.**
  - Slope 95% interval: [−3.305, −2.450].
  - In-sample R² = 0.720.
  - In plain words: **1 °C warmer March → full bloom about 2.9 days earlier.**
- **Prediction (expanding window, 47 test years):**
  - March was chosen every time.
  - March: RMSE **2.52 days**, predictive R² **0.693**.
  - February–March: RMSE 3.00 days, predictive R² 0.565.

**How to say it:** "The fitted slope tells you the association; the holdout tells you it actually predicts. They answer different questions."

### 4.3 Does the March relationship hold at other stations? (Table 1)

- **Method:** the same one-variable regression, fitted at each of the 20 weather stations, using the tree species actually observed each year. Iwamizawa changed species in 1981, so it is split in two, giving 21 groups.
- **In-sample R²:**
  - Median 0.581 for first bloom and 0.503 for full bloom.
  - It varies widely: Fukui and Osaka are about 0.77; Iwamizawa's Somei-yoshino years are about 0.07; Kagoshima's full bloom is 0.04.
- **Southern stations (Kagoshima, Miyazaki) are weak.** That foreshadows Section 9: there, winter temperature also matters.
- **Chronological check** (train through 1980, 1990 or 2005; 58 comparisons per stage):

  | Window | First bloom: RMSE / predictive R² | Full bloom: RMSE / predictive R² |
  |---|---|---|
  | March | 3.63 / 0.427 | 3.49 / 0.366 |
  | February–March | 3.52 / 0.491 | 3.82 / 0.295 |

  February–March is slightly better for first bloom, and March for full bloom. No single window wins everywhere.
- The test windows overlap (1991–1994), so the 58 comparisons are not independent.

**Likely question:** *Why is Kagoshima so poor?*
Kagoshima is warm-wintered, so March warmth is not the whole story; chill shortage also delays bloom there. Section 9 tests exactly this.

---

## 5. Station network and geography

**Trends (1961–2010, 73 eligible stations):**

- 98.6% of stations show full bloom getting earlier.
- The median trend is −1.27 days per decade.
- Two later overlapping windows agree: 98.0% and 97.9% of stations advancing; medians −1.36 and −1.62 days per decade.

**Duration** (days from first to full bloom) behaves differently:

- **Across latitude:** duration trends become more negative further north.
  - Slope −0.076 days per decade per degree of latitude, 95% interval [−0.112, −0.041].
  - A spatial-block interval, which allows for neighbouring stations being alike, is [−0.159, −0.042].
- **Against temperature (20 stations, Table 2):** the answer depends on which temperature window you use.

| Window | Median slope (days/°C) | Plain reading |
|---|---|---|
| November to first bloom | +0.52 to +0.57 | Warmer pre-bloom season → longer bloom period |
| First bloom to full bloom | −0.24 to −0.23 | Warmth *during* blooming → shorter bloom period |
| Last 30 days before first bloom | about 0 | No relation |
| February–March (old fixed window) | +0.63 to +0.69 | Depends on the broad window |

- The slopes are "year-adjusted": they control for the long-term trend, so they are not just two things both trending over time.
- The ranges come from using different historical climatologies to define the windows.
- **Why the opposite signs?** Don't use the earlier explanation that a warm season brings first bloom earlier, into cooler days, so the rest of the flowers open more slowly. We tested it after the report was written (research log H66), and it is not supported.

**Section 5.1, why warmth before bloom lengthens flowering (Table 3, Figure 4; research log H66).** It covered 81 Somei-yoshino stations and 5,023 seasons; the median bloom period is 6 days.

| What was checked | Result |
|---|---|
| Warmth Nov → first bloom | +0.69 days per °C (longer), at 76/81 stations. Confirms Table 2 on the full network. |
| Warmth in the 4 days after first bloom | −0.45 days per °C (shorter), at **81/81** stations |
| Do the links of the "earlier into cooler" chain exist? | Yes. 1 °C warmer before bloom → first bloom 3.4 days earlier; each day earlier → the following days 0.11 °C cooler |
| Does that chain explain the lengthening? | **No.** Holding after-bloom warmth fixed leaves the pre-bloom effect at +0.82, so none of it is explained. A warm pre-bloom season usually also brings warm days after bloom, which cancels the chain. |
| Prediction | Adding the two temperatures cuts error on each station's last 15 seasons from 2.24 to 1.86 days (better at 72/81 stations) |

- **Where the lengthening comes from (looked at after the main test):**
  - almost all of it comes from **February-to-bloom** warmth (+0.64 days per °C), not December–January (+0.11);
  - it is **absent at cold northern stations** and strongest where winters are mild (+0.89 at stations with winters of 7 °C or more).
- **Safe way to say it:** "Warmth before bloom spreads flowering out and warmth during bloom compresses it, at almost every station. We tested whether the first happens because an early bloom meets cooler days, and it doesn't. The lengthening comes from February–March warmth at mild-winter stations. Why is still open."
- **One untested possibility:** at mild-winter stations, a warm February–March lets the most advanced buds open well before the rest. Present this only as a possibility.

**Figure 3:** mean bloom date, bloom trend and duration trend against latitude.

**Likely question:** *Is the latitude pattern causal?*
No. Stations share regional climate and the species labels are incomplete. It is descriptive.

**Likely question:** *Why would warmth before bloom make flowering last longer?*
Say that we tested the obvious explanation (an earlier bloom meets cooler days) and it accounts for none of the effect. The effect is real and comes from February–March warmth where winters are mild, but its cause is not established.

---

## 6. Do the station records show cycles?

**Background:** the earlier report plotted *phase plots*: smoothed bloom date against its own year-to-year change. A loop in such a plot can suggest a cycle. But both axes come from the same data, so a loop is only a hint, and 70-year records are too short to show multi-decade cycles.

### 6.1 Smoothing and recurrence checks

- **The smoother decides the shape.** Interpolating splines give paths that reverse dozens of times; heavy smoothing leaves one or two reversals. Path shape alone says little.
- **Period scan:** the strongest periods explained only 10–18% of the leftover variation, and they moved when the trend removal changed. For example, Wakkanai's first-bloom peak ranged from 6.7 years to the 30-year search limit.
- **Climate-adjusted tests:** none of the 40 tests (20 stations × 2 stages) survived Holm correction.
- **Temperature link:** bloom anomalies did track February–March temperature anomalies in eight station-stage pairs (median r = −0.54). That is weather, not a cycle.

### 6.2 Prediction check (Table 4)

- **Setup:** train to 1990 and predict later years at 4 stations × 2 stages. Periods were chosen on training data only.

| Model | Median test RMSE (days) |
|---|---|
| Temperature only | **4.20** (best) |
| Trend only | 6.10 |
| Trend + temperature | 4.50 |
| Trend + temperature + selected period | 4.82 |
| AR(1) + trend + temperature | 4.45 |

- **Results:**
  - The periodic term helped in 1 of 8 tests.
  - The autoregressive model (using last year's date) helped in 4 of 8, but its median error was higher.

**Conclusion:** the cycle evidence does not reach the bar for claiming a cycle. That does not prove there are none; it means this analysis could not establish one.

---

## 7. Physical-response model tests

**Section 7 tests three model types.**

1. **Simple thermal baseline:** bloom when degree-days above 0 °C, counted from 1 February, reach 400. It performed poorly. It ignores chill and treats all stations and species alike.
2. **Restoring-force model, dD/dt = −kD + c.** The idea: bloom date is pulled back towards an equilibrium each year.
   - It explained almost nothing (R² < 0.003 at four stations).
   - Its relaxation rates were indistinguishable from zero.
   - In plain words: **this year's bloom date carries almost no memory of last year's.** This matters again in Section 8.
3. **Moving-equilibrium model (Eq. 2),** loosely following the time-varying forcing idea of Sunny et al.: D = station constant + φ × last year's date + β × temperature + trend.
   - Median RMSE 4.32 days, against 4.05 for the station baseline.
   - Better at 9 of 19 stations.
   - φ was never distinguishable from zero.

**Matched comparison (Figure 6, Table 5):** all models, the same 20 stations, the same folds.

| Model | Chron. first | Chron. full | LOSO first | LOSO full |
|---|---|---|---|---|
| February–March baseline | **3.41** | **3.83** | **4.46** | **4.90** |
| Calibrated degree-day | 5.99 | 6.01 | 16.33 | 16.89 |
| Q10 exponential | 4.79 | 4.86 | 5.45 | 5.68 |
| Sigmoid response | 5.05 | 4.93 | 6.25 | 5.45 |
| Learned monotone spline | 5.44 | 5.16 | 6.58 | 5.48 |

- The baseline wins every column.
- The degree-day model is catastrophic for unseen stations (16 days).
- Predictive R² (Panel A2) tells the same story. Every process model has R² near or below zero; for example, degree-day LOSO is −8.5 and −10.9.
- **What the other models are:** Q10, sigmoid and spline are different shapes for how development speed depends on temperature, fitted once and shared by all stations.

**Why does degree-day fail for new stations?** One fixed heat requirement cannot fit both Kagoshima and Aomori. Real requirements vary with place, and with how much chill the trees received.

### 7.1 Limits of daily temperature data (Table 5, Panel B)

- **The test:** chill is properly measured in *hours* at 0–7.2 °C, but the JMA archive mostly has daily values. We rebuilt hourly temperatures from daily maxima and minima, using Linvill's method and a piecewise-linear method, for three seasons with real hourly data (Kyoto 2021–22 and 2022–23, Kagoshima 2022–23).
- **Temperature fit:** the rebuilt curves were reasonable, with errors of about 1.1–1.2 °C (MAE).
- **Chill hours:** these were still wrong.
  - At Kyoto the reconstructions **undercounted** (for example 1,790 observed vs 1,699 and 1,649).
  - At Kagoshima the direction of the error depends on the method: Linvill overcounts (652 vs 606) and piecewise-linear undercounts (546).
- **Conclusion:** three seasons cannot give a chill threshold, and proper chill models (chill portions, the Dynamic Model) need real hourly data and cultivar information.

**Link to Section 9:** because hourly chill cannot be rebuilt reliably, Section 9 uses a simpler daily measure: mean December–January temperature.

---

## 8. Phase-wise parameter changes (the professor's request)

**The paper:** Sunny, Balakrishnan & Kurths (2023), *Predicting climatic tipping points*, Chaos 33, 021101. They model global CO₂ emissions N(t) with a logistic growth law: dN/dt = A₀ + rN(1 − N/K).

- **Phases:** the growth rate r, capacity K and source A₀ are constant within each "growth period" and change between periods.
- **The ramp:** the change between periods follows λ(t) = ½[tanh(μt/2) + 1], where μ is how fast the parameters switch.
- **Within one period** the solution is an S-shaped tanh curve.
- **Tipping:** they then ask whether the switching speed μ exceeds a critical value μc.

**Our two adaptations:**

1. **The tanh curve itself** fitted to bloom dates.
2. **Eq. 4:** keep the March-temperature regression, but let its intercept, trend and temperature slope each change between phases through the same logistic ramp.

**One important difference from the paper:** the paper finds its periods from peaks in dN/dt plotted against N. Station series are too noisy for such peaks to show up, because year-to-year scatter is much larger than the trend. So for Sections 8.1–8.4 we **searched over candidate phase midpoints and widths using training years only**. Section 8.5 runs the paper's own method on the one series where it can work.

### 8.1 Kyoto 1881–2005 (Table 6, Figure 7)

- **Setup:** 118 years with temperature. Zero, one or two transitions, each phase at least 15 years, ramp widths 2–40 years, AICc to choose. Trained through 1960, 1970, 1980 or 1990.
- **AICc chose zero transitions every time.**

| Training through | 1960 | 1970 | 1980 | 1990 |
|---|---|---|---|---|
| No transition (RMSE days / R²) | **2.79 / 0.615** | 2.82 / 0.571 | 2.95 / 0.605 | **2.15 / 0.593** |
| One transition | 4.26 / 0.103 | 2.93 / 0.538 | 2.94 / 0.609 | 4.73 / −0.974 |
| Two transitions | 3.04 / 0.542 | **2.81 / 0.575** | 5.08 / −0.170 | 3.02 / 0.196 |

- **Constant slope wins or ties:** it was best at 1960 and 1990, and within 0.02 days of the best at 1970 and 1980.
- **Phase timing is unstable:** midpoints were often near 1896 and 1912–1918, but the second ramp's width jumped from 2 to 40 years between cutoffs.
- **The slope is unstable too:** the later-phase slope ranged from −4.96 to +1.52 days/°C, which is not credible. The constant slope is −2.45 to −2.72.
- **Figure 7:** panel (b) shows how wildly the slope can swing when allowed to change, while panel (c) shows that it does not reduce error.

### 8.2 The tanh solution at 74 stations (Figure 8)

- **Setup:** the paper's in-period curve D = c₀ + c·tanh[a(t − T)], fitted per station (trained through 1990, tested from 1991), against a straight trend line.
- **Results:**
  - Median RMSE: tanh 10.64 vs linear 6.31 days (first bloom); 10.82 vs 5.53 (full bloom).
  - Tanh was better at only 11 and 9 of 74 stations.
  - At Kyoto, the tanh fits a near step at 1989 and then stays flat (10.8 vs 4.8 days).
- **Why it fails:** steepness hit the upper limit at about 70 of 74 stations, so the switching speed (the analogue of μ) **cannot be estimated**. The flat level after the step comes from the curve's shape, not from the data.

### 8.3 Adding temperature to the phase curves (Figure 9)

- **Setup:** 1- and 2-phase S-curves plus each year's March temperature anomaly, at 19 stations, compared with plain March regression.
- **Results:**
  - Temperature improved every phase curve; for example, one S-curve went from 5.73 to 4.52 days.
  - **Plain March regression was still best at every cutoff:** 3.49, 3.18 and 4.08 days, with predictive R² 0.46, 0.43 and 0.29.
  - The 2-phase curve won only 5/28, 9/36 and 12/36 groups.
  - Trained through 1990, the phase curves extrapolated very badly (median 21–50 days).

### 8.4 Transfer to an unseen station (Figure 10)

- **Setup:** Eq. 4 with pooled February–March temperature and latitude, leaving out one whole station at a time (17 Somei-yoshino and 4 Ezo-yamazakura cohorts). Ramp settings were chosen inside the training stations only.

| Model | Median RMSE, first / full bloom (days) |
|---|---|
| Phase ramp | 4.28 / 4.86 |
| Temperature + latitude | 4.38 / 4.71 |
| Temperature + latitude + linear trend | 4.24 / 4.66 |

- **Against the trend model,** the ramp won 11 of 21 folds for each stage. The median change was −0.01 and −0.07 days, which is essentially zero.
- **Species effect:** the Ezo-yamazakura stations transferred poorly under every model.

### 8.5 The paper's Algorithm 1 on the 1,200-year Kyoto record (Figures 11–13)

**Why here:** the long Kyoto record is the one series in the project that looks like the paper's CO₂ curve: long, smooth when filtered, flat for centuries, then changing. So we ran Algorithm 1 **as written**:

1. Smooth the dates with a cubic smoothing spline.
2. Take the rate of change dD/dt from the spline.
3. Put phase boundaries where |dD/dt| is lowest, so each phase holds one peak of change, as in the paper.
4. In each phase, fit the quadratic dD/dt = A₀ + rD − (r/K)D² and convert it into the S-curve solution.
5. The paper does not fix how much to smooth, so we repeated everything at smoothing scales of 30, 50, 100 and 150 years.

**Results:**

- **The number of phases depends on the smoothing:** 66, 50, 21 and 13. Nothing in the data picks one answer.
- **One boundary is stable:** the 1830s (1830–1837) appears at every scale. This is the start of the modern advance, close to the 1850 split of Section 4.
- **The "equilibrium" is not identified:** the date the last phase would level off at is 82.9, 93.9, 85.9 or 87.9 DOY depending on smoothing. At the 150-year scale the curve has not even bent yet.
- **Shuffled-data test (Figure 12):** we shuffled the dates randomly across years (200 times) and ran the same algorithm. Shuffled data fit just as well:
  - phase curves R² ≈ 0.999 in every case;
  - quadratic R² 0.92–0.94 (shuffled) vs 0.93 (Kyoto) at 50 years;
  - similar numbers of phases.

  So **good per-phase fits are produced by the method itself**, not by real logistic phases in the data.
- **Forecast test (Figure 13):** run on 1850–1950 and extrapolate the last phase to 1951–2010.

  | Model | RMSE (days) |
  |---|---|
  | Last phase, 50 / 100 / 150-year smoothing | 5.5 / 5.6 / 5.2 |
  | Last phase, 30-year smoothing | 26.6 |
  | Straight line, 1851–1950 | **5.0** |
  | 1921–1950 average | 6.9 |

  All the models predict too late, because the advance sped up after 1950.
- **μ and μc** were not estimated. The phases join as steps, and a smoothed curve contains no information on how fast parameters switched.

### 8.6 What this shows

- **Five tests, one answer:** phases improve in-sample fit but never improve prediction.
- **On the long Kyoto record:** phases depend on smoothing and fit shuffled data just as well; only the 1830s boundary is real.
- **The tipping analysis (μc) was not attempted, for two reasons:**
  1. The switching speed is not identifiable in any of our fits.
  2. Bloom date is not an accumulating quantity like CO₂. Section 7 showed that this year's date has almost no memory of last year's, so an equation of the form dD/dt = f(D) has no physical meaning for bloom dates.
- **Conclusion:** no regime shift or tipping point in flowering.
- **The link to Section 9:** the same idea, parameters that change from one piece to the next, works when the pieces are **winter-temperature ranges instead of time periods**.

**Likely questions on Section 8:**

- *Did you do what I asked?* Yes, in five ways, including the paper's exact algorithm on the one series long enough for it (8.5). The station analyses had to replace peak-finding with a search over candidate boundaries, and the report says so.
- *Why no tipping-point calculation?* The transition speed μ cannot be estimated from any of our fits; the steepness hits its limit. Comparing μ to μc would be comparing an optimiser's bound with a derived number. And bloom date is not a stock variable, as Section 7 shows.
- *Is it fair to say the method "fits noise"?* For the per-phase fits, yes: shuffled dates give the same R². The 1830s boundary is the one feature that stands out.
- *What would it take to make it work?* A driver that behaves like a stock. Bloom date doesn't, but the cumulative chill or heat a tree receives might. That is beyond this report.

---

## 9. Does a warm winter delay bloom? (the new result)

**The biology:** cherries need a period of winter cold (chilling) before spring warmth can make them flower. If a winter is too warm, the chill requirement is met late, so bloom can come **later**, even though warmth normally makes it earlier. Hsu, Yun & Kim (2023) report this for Somei-yoshino at low latitudes in Japan.

**How we did it:**

- **The plan was written and committed before any model was fitted.** It fixed the variables, models, tests, hypotheses and a decision rule. So the results cannot have been tuned to look good.
- **Pilot first:** 17 stations, about 1,150 seasons. It met the decision rule, so we extended to the full network.
- **Full network:** 81 Somei-yoshino stations, 5,097 first-bloom seasons, 1953–2024. Only years in which the observed tree was Somei-yoshino are used. The 64 extra stations' daily temperatures were downloaded by hand from JMA's bulk download tool.
- **Variables:**
  - **W** = mean December–January temperature (the winter variable).
  - **F** = mean temperature over the 30 days before the station's average bloom date (spring forcing).
  - **Chill days** = days in November–February with a daily mean of 0–7.2 °C.

**The model (Eq. 5):**

D = station constant + β_F·F + β₁·W + β₂·max(0, W − θ)

- Below θ, the winter slope is β₁.
- Above θ, it is β₁ + β₂.
- θ is chosen from a grid of 4–10 °C.

This is a **two-piece model**, the same idea as Section 8, with pieces in winter temperature instead of time.

**Compared against:**

- forcing only (no winter term);
- a straight-line winter term;
- a chill–forcing model: bloom when spring heat above 5 °C reaches a requirement, and the requirement falls as chill days increase.

**Main test:** hold out each station's **warmest 20% of winters**, train on the rest, and predict the held-out ones. This is the hardest test for a forcing-only model, which has never seen such warm winters.

**Results (Figure 14, Table 7):**

1. **The sign switches.**
   - Fitted per station, a warmer winter **delays** bloom at **all 22** stations with mean winter temperature of at least 7 °C.
   - It **advances** bloom at **all 20** stations below 3 °C.
   - Figure 14a shows this: flat or negative on the left, rising steeply on the right.
2. **Where it switches** (Figure 14b), pooled:
   - Bloom moves slightly earlier as winters warm (−0.26 days/°C), up to about **7.5 °C** (95% interval 5.5–8.0).
   - Above that, bloom moves **later by about 2.8 days per °C**.
   - Full bloom: 7.0 °C.
3. **Prediction** (Figure 14c):

   | | First bloom | Full bloom |
   |---|---|---|
   | Warm-station median RMSE, forcing only → with bend | 4.33 → 3.37 days | 4.44 → 2.91 days |
   | Median paired improvement (95% interval) | 1.05 days (0.55–1.26) | 1.40 days (1.26–1.99) |
   | Warm stations improved | 19 of 22 | 22 of 23 |
   | Cold stations | not hurt (−0.14) | not hurt (−0.09) |

4. **A single straight-line winter term is the wrong fix.** On held-out *cold* winters, it adds 0.8–1.5 days of error at cold stations, because one slope cannot fit both regimes.

**Checks (last three rows of Table 7):**

| Check | Bend θ (first / full) | Warm-station improvement (first / full) | Verdict |
|---|---|---|---|
| Split stations at weather-station moves | 7.0 / 7.0 °C | 1.00 / 1.45 days | Unchanged |
| Spring temperature as a curve (cubic), not a line | 7.5 / 7.0 °C | 0.93 / 1.42 days | Unchanged: the bend is not hidden spring curvature |
| Without the 3 subtropical islands (Hachijojima, Miyakejima, Tanegashima) | **5.75 / 6.0 °C** | 0.76 / 1.20 days | Bend moves lower and is gentler, but still improves prediction |

**So:** the bend is real and robust. Its **exact position is known only to within about 6–7.5 °C**, because the three warmest island stations pull the estimate up.

**Two technical points if asked:**

- **Why does Figure 14a say 3.8 °C?** That is where a *straight line* through the station effects crosses zero. The station effects are flat until about 4 °C and then rise steeply, so a straight line crosses zero early. The bent-line model in 13b describes the actual shape better.
- **Why do the checks count as honest?** The checks were written into the plan, with pass/fail criteria, before they were run. The island check **failed** its pre-set location criterion (6.5–8.5 °C), and the report says so and gives the wider range.

**Limits (end of Section 9):**

- Warm winters tend to come before warm springs, so the winter effect is estimated alongside spring temperature, not separately.
- Chill days come from daily means, not hourly temperatures.
- Only one cultivar (Somei-yoshino).

**Likely questions on Section 9:**

- *Isn't this already known?* Hsu, Yun & Kim (2023) report delayed bloom at low latitudes. Our additions: the observed tree species checked every year; an estimated switch temperature with uncertainty; a test on held-out warm winters; and robustness checks.
  - **Be honest:** we have read only their abstract so far, so we do not claim novelty in the report.
- *Why December–January?* It is the core of the chill period and was fixed in the plan before fitting. Using November–January moves the switch to about 8.75 °C, but the pattern is the same.
- *Why does it matter?* As winters warm, more southern stations cross the switch. There, further warming will delay bloom rather than advance it, so simple "warmer = earlier" projections will be wrong in the south.
- *Is the chill–forcing model better?* It helps cold stations in the chronological test, and helps warm stations for full bloom. But the bent line is the most consistent winner on warm winters.

---

### 9.1 Has winter warming already slowed the advance? (Table 8, Figure 15)

**The idea:** if warm winters delay bloom, then as winters at warm stations rise past the bend, they should take back part of the advance that spring warming brought.

- **Winters above the bend became common:** at the median warm station, 35% of winters were above 7.5 °C in 1953–1987 and 78% in 1988–2024. At cold stations the share stayed at zero.
- **The test:** for each station, the trend in the part of bloom date that spring temperature does not explain. It should be positive at warm stations, not at cold ones, and vanish once the bend is in the model. All three hold.
  - Warm stations: +0.20 days per decade (first bloom), +0.33 (full bloom), positive at 19/22 and 20/23 stations.
  - With the bend in the model, about zero.
- **In plain words:** spring warming moved warm-station bloom 1.1–1.2 days per decade earlier; winter warming took back 0.2–0.4 of those days, **about a fifth to a third**.
- **Why the raw trends don't show it:** spring also warmed more at warm stations, so their bloom advanced about as fast as at cold stations. The winter effect only appears when the trend is split.

### 9.2 What further warming would do (Figure 16)

Every daily temperature raised by 1, 2 or 3 °C, and the fitted model asked for the mean change in bloom date.

- **Without the bend:** every station blooms 3.3, 6.6, 9.9 days earlier (first bloom).
- **With the bend:**
  - cold stations about the same;
  - at +2 °C the five warmest stations bloom only 1.0–1.4 days earlier;
  - no station is predicted to bloom later.
- **Say it as:** "the model expects the advance at the warmest stations to slow towards zero, not reverse."
- **Caveat:** this is what the fitted model implies, not a forecast. Most warmed winters at the warmest stations are warmer than any in the record.

## 10. Has bloom become more sensitive to spring warmth? (Table 9, Figures 17–18)

**Background:** the professor asked the team to work in pieces of 4–6 years. This section uses that idea on our weather data.

**What we did:**
- Cut 1953–2022 into fourteen five-year pieces.
- In each piece, measured how many days bloom moves per °C of spring warmth (the 30 days before usual bloom).
- Used only year-to-year differences inside the piece, pooled over warm, other and cold stations.
- Fitted a trend across the pieces.

**What we expected:** the response would *weaken* at warm stations as winters warmed. This was written down before running.

**What we found, the opposite:**
- The response became **stronger in every group**, by about 0.1–0.2 days per °C per decade.
- That is roughly 3 days earlier per degree in the 1950s and roughly 4 by the 2010s.
- Pieces of four and six years give the same direction.
- Moving the spring window with each piece's own bloom date gives the same answer.
- **Full bloom, warm stations:** they strengthened less, and that disappears once winter temperature is in the model. This is the same winter effect as Section 9.1.

**10.1 What could explain it?** Method: build a bloom model, produce model bloom dates for every season, and run exactly the same five-year analysis on them. An explanation works if the model's dates also strengthen.

| Explanation | Result |
|---|---|
| Fixed heat requirement (warmth above 5 °C since 1 Feb) | Expects no change or weakening (+0.02 / +0.09) |
| Requirement falls with winter chill | Chill clearly matters (more chill, less warmth needed; better fit). It removes the weakening for full bloom but doesn't create the strengthening |
| Day length added | No change |
| S-shaped temperature response | Closest: at most a third of the observed trend |
| Base temperature 0 °C | No |
| Temperature-record breaks | Trend unchanged without them |
| Thermometer noise (neighbours' temperature used instead) | Trend slightly stronger, so not noise |

**Bottom line:**
- The stronger response is real and not a measurement artefact.
- None of the models we tried reproduces it.
- The one thing we could not test is a change in how bloom itself was observed (replaced or ageing specimen trees, observer criteria). There is no record of it in our data.

**Likely questions on Section 10:**
- *Is this the same as the teammate's piecewise work?* No. His pieces fit the bloom dates themselves; ours measure the temperature response inside each piece.
- *Why is a single piece so different from the next?* Five years hold little temperature variation, so single pieces are noisy (−1 to −6 days per degree). Only the trend across pieces is interpreted.
- *Why not say chilling explains it?* Chilling explains the warm-station difference for full bloom, but not the strengthening itself. The test set beforehand says "not explained".

## 11. Does the Kuroshio matter beyond air temperature? (Figure 19)

**The question:** in some years the Kuroshio current swings far south off Tokai (a "large meander", most recently 2017–2025). Does its path explain anything about bloom once local air temperature is in the model?

**What we did:**
- Took nine Pacific-coast and Izu-island stations along the current's path, chosen before looking at the data.
- For each season, took the part of bloom date the bent-line model doesn't explain.
- Compared coastal minus all other stations against JMA's Kuroshio latitude index.

**Result: no clear added information.**
- Coastal stations bloom slightly later in southern-path winters: +0.27 (first) and +0.48 (full) days per standard deviation.
- Both intervals include zero.
- All the estimates point the same way, and held-out predictions improved slightly at all eight test stations.
- **Say it as:** "a consistent hint, but too small to resolve with about six meander episodes."

## 12. Summary

- **Kyoto record:** long-term change, with the modern advance starting around 1830–1850.
- **March temperature:** gives station-specific prediction with modest skill. Best Kyoto result: RMSE 2.52 days, predictive R² 0.693 over 47 held-out years.
- **Baselines:**
  - Chronological: February–March regression, 3.41 / 3.83 days (first/full).
  - Unseen stations: pooled February–March + latitude, 4.46 / 4.90 days.
  - Degree-day model: 5.99 / 6.01 days chronologically and 16.3 / 16.9 days for unseen stations.
- **Which window is best depends on the task:** February–March for first bloom, March for full bloom.
- **No limit cycle, no tipping point.**
- **The one addition that improved prediction is the winter bend:** above about 6–7.5 °C, warmer winters delay Somei-yoshino bloom, and modelling it cuts warm-winter error by 0.8–1.4 days.

---

## 13. Limitations and next data

- **Data coverage:** Kyoto is one site, station coverage is uneven, and species labels are incomplete.
- **Shared climate:** stations share regional climate, so they are not fully independent.
- **Uncertainty:** intervals describe only our samples and splits.
- **Hourly data:** the three hourly seasons only test feasibility.
- **The winter bend:** it uses daily means and one cultivar, and its position depends on three island stations.
- **Proper chill models** need long hourly records and cultivar data.
- **Future work:** add sea-surface temperature and Kuroshio exposure.

## Appendix A (Figure 20)

The distribution of full-bloom trends from the broader table, excluding Taiwan and Kurile cherry and the Kutchan species change. This is context for Section 5.

---

## What changed since the interim report (14 November)

The interim report (8 pages) had Sections 1–7, the summary and the limitations. Since then:

1. **Predictive R²** was added alongside RMSE throughout:
   - in the methods (Section 3);
   - for Kyoto (0.693 vs 0.565);
   - as a new Panel A2 in Table 5;
   - in the summary.
2. **New Section 4.3 and Table 1:** the March regression at all 20 weather stations (21 species groups), plus a chronological check comparing March with February–March (58 comparisons per stage).
3. **New Section 8, phase-wise parameter changes (the professor's request):**
   - Kyoto ramps (Table 6, Figure 7);
   - the paper's tanh curve at 74 stations (Figure 8);
   - phase curves with temperature (Figure 9);
   - unseen-station transfer (Figure 10);
   - the paper's Algorithm 1 on the 1,200-year Kyoto record, with shuffled-data and forecast tests (Figures 11–13).

   Result: no phase model beats simple temperature regression on held-out data.
4. **New Section 9, the winter chill threshold:**
   - a pre-registered study, first as a 17-station pilot, then on 81 stations;
   - 64 stations' daily temperatures downloaded from JMA;
   - checks for weather-station moves, spring curvature and island stations (Figure 14, Table 7).

   Result: winter warming delays bloom above about 6–7.5 °C, and modelling this improves warm-winter predictions by 0.8–1.4 days.
5. **Abstract, data section, summary and limitations** updated to include Sections 8 and 9, and the two sections are linked: both are "parameters that change between pieces".

The analyses are logged in `docs/research_log.md`: Section 8 is H46, H55, H57, H58 and H60; Section 9 is H61–H63. Every number in the report is traced to its source file in `docs/claims_ledger.csv`.

## Done after the 3 December report

Sections 5.1, 9.1, 9.2, 10 and 11 were added after the 3 December version; their walkthroughs are above. One analysis stays out of the report:

- **H64, cycles in the 1,200-year Kyoto record.**
  - A slow rise and fall of about ±2 days, roughly every 165 years, beats shuffled and year-to-year noise.
  - It does not beat noise with century-scale memory, and it is unclear in the early record.
  - So this is a wobble, not a demonstrated cycle. The figure is `plots/piecewise/kyoto_spectrum_cycles.png`.

The new analyses are H65 (§9.1–9.2), H66 (§5.1), H67 (§11) and H68–H71 (§10) in `docs/research_log.md`; their claims are CL43–CL53 in `docs/claims_ledger.csv`.
