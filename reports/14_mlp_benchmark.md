# Small MLP benchmark

Completed 2026-12-11. This quick MLP does not improve the point estimate over M2 + location or over a linear control with identical inputs. The paired intervals include zero, so the experiment does not establish a reliable difference. It supplies no evidence to replace the regression model with this MLP.

## Predeclared quick-test design

- Five numeric inputs: log(1 + prior wins), log(1 + prior finalist appearances), log(1 + prior same-grade wins), recency-decayed earlier wins, and nearby-win history. No budget inputs.
- To keep this test small, fix the decay half-life at **5 years** and distance scale at **25 miles**, and fix the additive firm-effect ridge at **4**. These settings are not the fully tuned M2 + location settings.
- One **tanh** hidden layer, **4 or 8 units**, scalar output utility, plus the same kind of additive firm effects as M2. Unseen firms have zero firm effect. The nonlinear network has 28 or 56 parameters, plus the firm effects; the matched linear control has five coefficients plus firm effects. There is no output intercept because a common utility intercept cancels inside a list.
- Convert utilities into a softmax **within each finalist list** and minimize winner-level grouped log loss. This is a listwise choice model, not a row classifier normalized after fitting.
- Tune network width and ridge **1, 10, or 100** on inner walk-forward losses. Ridge penalizes all network weights and hidden biases; firm effects have a separate fixed penalty. Fit each candidate with seeds **20261020, 20261021, 20261022** and average their probabilities before calculating loss. Seeds are never selected based on performance.
- Train with L-BFGS and analytic gradients. A finite-difference gradient test verifies the implementation. Failed convergence gets one retry, then raises an error instead of silently scoring a failed fit.

## Comparisons and validation

The matched linear control uses exactly the five numeric inputs, fixed feature scales, and fixed firm penalty above; its coefficient ridge is independently tuned over the same three ridge values. The stored, fully tuned **M2 + location** remains the practical benchmark. Its larger feature-scale and penalty search is different, which is why the matched control is also reported.

Outer tests use 2014–2026, fitting only earlier years. Each outer year tunes on the four preceding observed years, each with its own earlier training data. Scaling is estimated on training rows only. The location history is read from the audited snapshot, whose original model-frame hash is checked; history uses strictly earlier dates. Decayed history is recomputed from the same frame. Coefficients stay fixed within each test year while earlier selections can update history.

The six neural settings, three linear settings and random seeds were fixed before the run. Fold results are cached to avoid fitting the same setting repeatedly. This is a deliberately narrow benchmark, not a broad architecture search.

## Results

| Window | Model | Rankings | Log loss | Gain vs M2 + location (95% interval) | Gain vs matched linear (95% interval) |
| --- | --- | ---: | ---: | --- | --- |
| 2014-2026 | M2_location | 174 | 0.9591 | 0.0000 [0.0000, 0.0000] | 0.0114 [-0.0073, 0.0311] |
| 2014-2026 | matched_linear | 174 | 0.9706 | -0.0114 [-0.0311, 0.0073] | 0.0000 [0.0000, 0.0000] |
| 2014-2026 | MLP | 174 | 0.9753 | -0.0162 [-0.0387, 0.0068] | -0.0047 [-0.0240, 0.0162] |
| 2019-2026 | M2_location | 99 | 0.8919 | 0.0000 [0.0000, 0.0000] | 0.0120 [-0.0175, 0.0395] |
| 2019-2026 | matched_linear | 99 | 0.9039 | -0.0120 [-0.0395, 0.0175] | 0.0000 [0.0000, 0.0000] |
| 2019-2026 | MLP | 99 | 0.9144 | -0.0225 [-0.0578, 0.0147] | -0.0105 [-0.0395, 0.0194] |

Lower loss is better; positive gain means the candidate improves on the named baseline. On 99 recent rankings, the MLP loss is 0.9144, versus 0.8919 for fully tuned M2 + location and 0.9039 for matched linear. The MLP gain versus M2 + location is −0.0225 [−0.0578, +0.0147]; versus matched linear it is −0.0105 [−0.0395, +0.0194]. The longer window also favors the linear point estimates.

All **327 neural fits converged**; **0** required a retry. Random initialization and nonlinear optimization are still model limitations; convergence is not proof of a global optimum.

Intervals use 2,000 paired ranking-resampled draws (seed 20261020), conditional on the fitted predictions. They do not refit tuning or account for temporal, district or repeated-firm dependence. The archive has already been used for sequential model exploration, so these are exploratory comparisons rather than untouched confirmatory tests. A larger MLP or a different regularization scheme could behave differently; this result supports keeping the existing simpler approach for now.

## Reproduce

```powershell
python scripts/build_mlp_benchmark.py
python -m pytest
```

No new package is required beyond the project’s existing NumPy, pandas and SciPy dependencies. Outputs are under `data/processed/mlp_benchmark/`: per-ranking losses, chosen settings, optimizer diagnostics, per-finalist ensemble probabilities, paired summaries, and input hashes/settings/library versions in run metadata. The source code, data and previous model outputs are unchanged apart from this new benchmark and its documentation.
