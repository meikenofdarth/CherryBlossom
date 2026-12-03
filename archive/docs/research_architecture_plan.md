# Research architecture: daily thermal-time model

This document translates the current research direction into a data and modelling workflow. The prioritized scientific questions and deliverables are in [research_roadmap.md](research_roadmap.md). Completed results remain in [research_log.md](research_log.md) and [data_inventory.md](data_inventory.md).

## Research target

Model bloom as a first-passage event in a temperature-driven accumulation process:

\[
\frac{dS}{dt}=R(T(t),L(t)), \qquad t_{bloom}=\inf\{t:S(t)\geq F^*\},
\]

where \(T(t)\) is daily temperature, \(L(t)\) is optional daylength, \(R\) is an estimated temperature response, and \(F^*\) is a thermal requirement. Fit first and full bloom as separate threshold outcomes initially. A two-threshold formulation can then generate duration.

The principal scientific output is a physically interpretable estimate of \(R(T)\) and an honest account of how well it transfers across time and stations.

## Data layers

### 1. Phenology observations

Maintain one row per station-year and retain:

- station identifier, name, latitude, longitude, and elevation where available;
- year and source;
- first-bloom and full-bloom dates and normalized day-of-year values;
- duration, computed consistently from the two dates;
- species label and confidence/assumption flag;
- observation and missing-data flags.

Keep Kyoto's long Aono history separate from JMA station observations. Record source overlap explicitly; do not count overlapping Kyoto observations as independent validation.

### 2. Daily weather

Create one row per station-day with:

- station identifier and date;
- daily mean and, where available, minimum and maximum temperature;
- weather source, coordinates, units, retrieval date, and quality flags;
- JMA-observed versus reanalysis/Open-Meteo provenance;
- missingness and interpolation flags.

The target season is November through May. Retain raw daily values unchanged and derive model inputs in separate, reproducible steps. Calculate daylength from date and latitude only for models that use it.

### 3. Weather validation

For each of the 20 JMA stations, compare alternate weather sources over paired dates and quantify bias, MAE/RMSE, seasonal differences, and missing coverage. Map alternative weather to the station consistently and document any elevation or coordinate mismatch. Do not silently fill JMA values with another source.

## Model and validation architecture

### Baselines and candidates

All models must use identical eligible station-years within a given comparison.

1. **Linear baseline:** the established temperature regression, refit within each training fold.
2. **Calibrated degree-day model:** estimate start date \(t_0\), base temperature \(T_b\), and threshold \(F^*\); do not carry forward the arbitrary 400-degree threshold.
3. **Parametric response models:** fit suitable sigmoid and Q10/Arrhenius-style alternatives.
4. **Learned response:** monotone spline for \(R(T)\), with smoothness control; evaluate daylength as an additional input only as a prespecified comparison.

The smooth-model training objective should make accumulated state at observed training bloom dates consistent across station-years, with parameters constrained to ensure nonnegative, monotone response where biologically intended. Prediction is the first threshold-crossing date from the fitted accumulation process. Report both the training consistency objective and held-out date errors so an objective improvement cannot be mistaken for predictive improvement.

Fit first and full bloom separately before testing a shared process with ordered thresholds. Estimate station-specific thresholds or offsets through partial pooling or explicit calibration, and report their stability rather than hiding them in a pooled fit.

### Validation splits

- **Chronological:** rolling-origin or prespecified forward splits; all preprocessing and parameter selection use training years only.
- **Spatial:** leave one station out, reporting each held-out station as well as pooled results.
- **New-station calibration:** within each held-out station, use increasing numbers of early/local calibration years to estimate \(F^*\), then score later years. Include zero-year pooled transfer as a reference.

Report RMSE, MAE, mean error, sample sizes, station counts, and uncertainty from resampling stations or years as appropriate. Preserve year gaps. Do not tune the response curve, seasonal window, or thresholds on held-out observations.

## Sensitivity analysis for duration

First recompute temperature summaries over station-specific bloom seasons. For the fitted process, perturb temperature on one calendar day at a time and estimate the resulting change in predicted first bloom, full bloom, and duration. Summarize these derivatives as calendar-day sensitivity kernels.

Simulate both bloom thresholds using observed daily weather and compare predicted versus observed duration--temperature slopes across latitude, including Kyoto and Wakkanai. A mismatch should trigger checks of phenology metadata, station practice, species assumptions, and weather representation before adding model complexity.

## Secondary analyses

After weather validation and the main thermal-response comparison, the roadmap permits:

- bloom-front speed from sliding-decade bloom-date gradients over latitude;
- detrended station-anomaly climate networks and comparison with the temperature network;
- a Matérn Gaussian-process field over latitude, longitude, and year;
- monotone GAM curvature/saturation checks and time-varying-location extreme-value analysis;
- a focused tipping-paper comparison using separately fitted transitions for Kyoto bloom and temperature, response timescale uncertainty, and time-varying temperature sensitivity.

These analyses are add-ons and should not delay the primary learned thermal-time model.

## Reporting and reproducibility

For every result, record the data version, weather provenance, station/year inclusion rules, model formula, training/test split, selected hyperparameters, metrics, and uncertainty procedure. Save fitted response curves with the corresponding training fold or final fit clearly identified. Keep the final report's claims aligned with validation: chronological success does not establish station transfer, and a mechanistic-looking equation is not evidence of a universal law.

The completed annual-dynamics analyses remain useful context but are not the current modelling focus. Avoid additional phase-plane/recurrence studies, SINDy-style discovery from noisy annual derivatives, convergent cross mapping, or deep models without new covariates.
