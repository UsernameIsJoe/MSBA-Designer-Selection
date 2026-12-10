# Nested walk-forward winner models

Run: 2026-12-10. Reproduce with `python scripts/build_walk_forward.py` after installing the repository dependencies. Uses local snapshots only; independent of the main pipeline and dashboard.

## Method

Outer tests cover 2014–2026, training on strictly earlier years. Each test year tunes on the four preceding observed years, each with its own earlier training data. Standardization uses training rows only. History excludes same-day and future wins. M0 uses log(1 + earlier wins); M1 adds log finals, log same-grade wins, and decayed wins; M2 adds ridge-pooled firm effects, with zero for unseen firms.

Ridge grid: 0.1, 0.3, 1, 3, 10, 30, 100; decay half-life: 2, 5, 10 years; firm penalty: 1, 3, 10, 30. Intervals resample rankings in paired draws (2,000; seed 20261020), conditional on the fitted predictions; they do not refit the full tuning process. They are not adjusted for multiple comparisons or temporal dependence. The repo specification comparisons use L-BFGS with up to 500 iterations, rather than the original BFGS/80 iterations, and refit each year rather than using the stored 2018 split. Firm-effects comparison penalizes firm effects only, matching the source implementation.

## Results

| Window | Model | Rankings | Log loss | Gain vs equal (95% interval) |
| --- | --- | --- | --- | --- |
| 2014-2026 | equal | 174 | 1.044 | 0.000 [0.000, 0.000] |
| 2014-2026 | shrunk_rate | 174 | 1.043 | 0.001 [-0.060, 0.058] |
| 2014-2026 | repo_logit | 174 | 1.063 | -0.019 [-0.105, 0.058] |
| 2014-2026 | repo_fe | 174 | 1.010 | 0.034 [-0.032, 0.095] |
| 2014-2026 | M0 | 174 | 0.984 | 0.060 [0.021, 0.096] |
| 2014-2026 | M1 | 174 | 0.993 | 0.051 [0.005, 0.092] |
| 2014-2026 | M2 | 174 | 0.985 | 0.059 [0.012, 0.104] |
| 2019-2026 | equal | 99 | 1.014 | 0.000 [0.000, 0.000] |
| 2019-2026 | shrunk_rate | 99 | 0.979 | 0.036 [-0.038, 0.105] |
| 2019-2026 | repo_logit | 99 | 0.981 | 0.034 [-0.060, 0.123] |
| 2019-2026 | repo_fe | 99 | 0.935 | 0.079 [-0.003, 0.157] |
| 2019-2026 | M0 | 99 | 0.947 | 0.067 [0.013, 0.120] |
| 2019-2026 | M1 | 99 | 0.941 | 0.074 [0.013, 0.130] |
| 2019-2026 | M2 | 99 | 0.930 | 0.084 [0.022, 0.144] |

Lower loss is better. M0–M2 beat equal chance in both windows under these intervals. Their differences are unresolved; M2 has the lowest recent point estimate, while M0 is the simplest. Every recent-window interval against the shrunk-rate baseline includes zero. This is modest predictive evidence, not a measure of design quality or panel motives.

## Outputs

The three CSV files under `data/processed/walk_forward/` store per-ranking losses, chosen settings, and the summary including intervals against shrunk rate. `run_metadata.json` records the input hash and grids.

## Feature experiment status

Budget similarity and nearby wins are now complete: see [Report 12](12_budget_location.md) for downloaded sources, reviewed joins, coverage and results. Same-grade and spacing additions below remain a separate proposed experiment.

Planned comparisons: M0 plus each of same-grade wins, similar-budget wins, nearby wins, and win-gap spacing, then all together, using the same nested protocol and paired gains against M0. Budget similarity uses Gaussian log-budget distance (sigma 0.25 or 0.5); nearby wins use exponential distance (10, 25, 50 miles); spacing uses the coefficient of variation of gaps with at least three earlier wins plus an availability flag. Match district/school/designer using reviewed aliases and report coverage before fitting.

The proposed eventual budget for the target project is explicitly retrospective and unavailable at selection: results using it must be labeled a retrospective size analysis, not a deployable forecast. Earlier project budgets must have board approval before the target selection. Regional districts use a reviewed main-town mapping. Multiple feature tests can produce chance improvements.
