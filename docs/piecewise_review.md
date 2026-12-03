# Professor's piecewise request: what it means, what exists, critique

**Written:** 2026-12-03. For discussion before any change to `docs/report.tex`.

## 1. What the professor is asking for

Paper: Sunny, Balakrishnan & Kurths (2023), *Predicting climatic tipping points*, Chaos 33, 021101 (`docs/jb_etal_chaos_tippingpts.pdf`).

Their recipe (Appendix A, Algorithm 1), applied to global fossil-fuel CO2 N(t), 1850–2020:

1. Smooth the series (cubic smoothing spline) and compute dN/dt.
2. Plot dN/dt against N. Within one *growth period* a logistic-with-source law
   dN/dt = A0 + rN − (r/K)N² is a downward parabola, so each period shows as one quadratic "peak".
3. Cut the record into periods, one peak each (they find 1943, 1953, 1962, 1980, 1999, 2009).
4. Fit (r, K, A0) separately in each period. Within a period the solution is
   N = ½[K + √(βK/r) tanh(½√(βr/K)(t − Tmax))], with β = Kr + 4A0.
5. Treat the parameters as step functions of time, joined by a smooth ramp
   λ(t) = ½[tanh(μt/2) + 1] (dλ/dt = μλ(1−λ)); μ is the speed of the parameter shift.
6. From the coupled (N, λ) system, find saddle–saddle connections and the critical rate μc.
   Tipping = μ > μc (rate-induced) or N at the ramp midpoint (N_transition) crossing a basin boundary.
7. Extrapolate the parameter trends (Table I) to predict the next transition.

So yes: "divide the data points, fit a function, change the parameters for each next piece" is steps 3–5.
The paper's *claim*, though, rests on steps 6–7, not on the piecewise fit by itself.

## 2. What has already been done

| ID | What | Result |
|---|---|---|
| H42 | Paper read; `kyoto_transition_models.py` fits one smooth logistic transition to Kyoto DOY | Broad transition (midpoint ~1966, 10–90% width ~137 yr); in-sample only |
| H43 | Kyoto: March-temp slope allowed to change through one tanh ramp, 4 chronological cutoffs | No stable gain over constant slope (e.g. 2.94 vs 2.95 d at 1980; much worse at 1990) |
| H46 | Paper's tanh phase solution per station (74 Somei stations), train ≤1990, test 1991+ | Worse than a linear trend: median RMSE 10.6 vs 6.3 d (first), 10.8 vs 5.5 (full); steepness at bound at ~70/74 stations |
| H55 | Kyoto, 0/1/2 logistic ramps changing intercept, trend and March slope (118 yr) | 0-transition chosen by AICc at every cutoff; ramps not consistently better, sometimes far worse |
| H57 | 19 JMA stations, 1- and 2-phase sigmoids ± March anomaly vs linear March | Temperature helps the sigmoids, but linear March wins at every cutoff; some sigmoid forecasts explode |
| H58 | Species-stratified LOSO with a smooth parameter ramp | Small, inconsistent gains (≈0.0–0.3 d); Ezo/Sargent cohorts transfer badly |
| Teammate | `nld_detailed_report.pdf`, `nld_dynamics_summary.pdf`: 1- and 2-regime tanh on 101 stations, BIC, fixed-point/potential analysis | BIC picks 1 regime at 98/101; scores are in-sample; 52 stations hit the steepness bound |

**None of these is currently in `report.tex`.** H46 was added and then removed when the report was reverted. The report mentions the paper once (§7, moving-equilibrium model, "loosely following") and has no reference list.

## 3. Critique

### 3a. Of the transfer from CO2 to bloom dates (applies to all of the above)

1. **State variable mismatch.** In the paper N is an accumulating stock whose growth rate depends on its own level, so dN/dt = f(N) has a physical meaning. Annual bloom DOY is not a stock: each year's date is set by that winter/spring's weather, and residual lag-1 autocorrelation is ~0.05 (teammate) — there is no year-to-year memory for an ODE in calendar time to describe. Fitting dx/dt = f(x) to DOY gives a curve-fitting device, not a dynamical model of the tree.
2. **Algorithm 1 cannot be run as written on 70-year station series.** Trend change is ~0.13 of the year-to-year noise (teammate), so dx/dt-vs-x plots are noise clouds and no quadratic peaks can be identified. Every existing implementation therefore skipped steps 1–3 and replaced them with a breakpoint grid + AICc/BIC. That is a reasonable substitute, but it is *not* the paper's phase identification, and the report should say so.
3. **The tanh solution forces a plateau.** Any fit of the in-phase solution assumes two equilibria and saturation; "progress toward the new equilibrium" and future bloom dates are consequences of the functional form (teammate's own caveat; H46 cap sensitivity). They cannot be evidence of saturation or of being "on the safe side" of tipping.
4. **Steps 6–7 (μc, N_transition, rate-induced tipping) have not been attempted anywhere, and probably should not be.** μ is not identified (steepness at its bound at ~70/74 stations in H46 and 52/101 in the teammate fits), so μ vs μc would be a comparison of an optimizer bound with a derived number. Note also the paper itself is in-sample: its "predictions" extrapolate step-function parameters (Table I) and are checked on two hindcast periods only.
5. **Temperature is the real driver.** All our held-out tests agree that observed March (or Feb–Mar) temperature explains most bloom variation and that changing parameters through time adds nothing stable once temperature is in. A breakpoint in bloom date that is really a breakpoint in temperature is not a phenological regime shift.

### 3b. Of our own tests

- H46 compares a 4-parameter tanh with a 2-parameter linear trend, *neither using temperature*. It shows the tanh extrapolates badly, which is mostly the plateau/steepness problem, not a test of "phases".
- H55/H43 are the closest to the professor's ask on Kyoto, but use only 118 years (1881–2005) where March temperature exists, so the 1850 change sits almost at the start of the window.
- H57's two-phase midpoints were restricted to 40/50/60% of the training span; a phase boundary outside that grid cannot be found.
- Folds overlap (1991–1994 in H57; cutoffs in H55), so fold counts are not independent wins.

### 3c. Of the teammate reports

- Abstract headline (MAE 3.87 d, "zero bias") is a full-record in-sample fit, not prediction.
- "Two-regime models improve R² by 5–16 points" is for forced 2-regime fits at chosen cities; BIC rejects them at 98/101 stations.
- Breakpoints "coinciding with the acceleration of warming" (1982–92, 1988–89, 1996–98) are not tested against temperature; at bound-hitting stations the date is effectively a step location in noise.
- Original parameter mapping used |c|; the summary corrects it (r < 0, A0 > 0 for advancing stations), so "carrying capacity" and the sign of A0 in the detailed report are not interpretable.
- The no-limit-cycle proofs are correct but follow from the model (1-D autonomous, monotone λ); they say nothing about the data.
- `nld_dynamics_insights.py`, `piecewise_nld_model.ipynb` and the parameter CSVs are not in the repo, and `plots/teammate_reference/` does not exist, so none of the numbers can be reproduced here.

## 4. The one faithful version not yet tried

The only series that resembles the paper's CO2 curve is the **smoothed Kyoto Aono record (812–2005+, 785 dates)**: long, smooth after a 30-yr filter, flat for centuries then accelerating after ~1850. Algorithm 1 can actually be run on it:

1. Smoothing spline (several smoothing levels, as the paper's φ) → dD/dt.
2. dD/dt vs D: look for quadratic segments; set phase boundaries from them (and compare with the descriptive 1850 split).
3. Fit (r, K, A0) per phase, step functions + tanh ramp, estimate μ per transition.
4. Report how phase boundaries and μ move with the smoothing level, and check whether a phase boundary is also a boundary in reconstructed/observed March temperature.

Caveats to state up front: the pre-instrumental part has gaps and dating uncertainty; the result is a descriptive phase decomposition, not a tipping claim; held-out checking is limited to fitting through e.g. 1950 and comparing the extrapolated phase with 1951–2025 (JMA Kyoto).

A cheaper alternative with a clearer biological reading: apply the piecewise logistic to **March temperature** (the driver, which is a growing series like CO2), then map to bloom date through the fitted Kyoto relation D = 119.55 − 2.878 T.

## 5. Suggested changes to `report.tex` (after discussion)

1. Add a short section "Phase-wise parameter changes (Sunny et al., 2023)": the recipe in 5 lines, what we adapted (breakpoint grid instead of derivative peaks), H55 Kyoto table and H57/H58 one-line summaries, and the 3a caveats.
2. Optionally add result of §4 (Aono Algorithm 1) as the faithful replication.
3. Keep in-text attribution only (the bibliography was removed at the user's request; see FINAL_REPORT_PLAN.md). Give Sunny, Balakrishnan & Kurths (2023), Chaos 33, 021101 in full once in the text.
4. Do not describe or cite the teammate's analysis in report.tex (FINAL_REPORT_BRIEF.md rule). Section 3c is for our own discussion only.
