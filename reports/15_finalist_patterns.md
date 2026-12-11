# Finalist timing and four history additions

Experiment run 2026-12-11. All comparisons add features to **M2 + location**, retaining its existing five feature coefficients and separate firm effects. No budget inputs enter this experiment.

## Predeclared comparisons

Each block is tested individually, plus one model containing every new block. Feature definitions and penalty settings were fixed before reading the completed outer-test results; they were not changed to select a favorable result.

| Addition | Definition | New coefficients |
| --- | --- | ---: |
| Same-district experience | log(1 + prior finalist appearances for the same client key) | 1 |
| Recent conversion | log((wins in previous 5 years + 0.5) / (finalist appearances in previous 5 years + 1)) | 1 |
| Win spacing | Coefficient of variation of gaps between earlier wins, plus an availability flag | 2 |
| Nearby same-grade wins | Earlier wins of the same known school category, weighted by exp(−distance / tau) | 1 |
| Finalist timing | Gap variability, appearance recency, their interaction, and the time since a dense finalist cluster, with availability flags | 7 |
| All additions | All five blocks above | 12 |

The separate win-spacing test preserves the earlier proposal; finalist timing is not substituted for it.

## Your finalist-timeline hypothesis

The seven finalist-timing terms are:

1. **Gap variability:** population standard deviation divided by the mean of the gaps between strictly earlier finalist appearances.
2. **Spacing available:** a flag requiring at least three earlier appearances and a positive mean gap.
3. **Appearance recency:** log(1 + years since the most recent earlier appearance).
4. **Earlier appearance available:** separates no history from a short elapsed time.
5. **Gap variability × appearance recency:** allows the association of irregular timing to change as time passes.
6. **Cluster recency:** log(1 + years since the latest appearance that ended a qualifying dense window).
7. **Earlier cluster available:** distinguishes no qualifying cluster from a recent cluster.

A qualifying window contains **at least three appearances in 183 days**, fixed in advance as an approximate six-month rule. A later isolated appearance does not reset the age of the earlier cluster. This is an operational density rule, not a fitted change-point detector or a claim that every qualifying window is unusually dense for that firm. A steady high-frequency sequence can also qualify; gap variability helps distinguish its rhythm.

The gap is measured from prior events to **the current selection date**, never to a future win. Timing features do not use whether the firm won its earlier finalist appearances. Win spacing and recent conversion intentionally use earlier wins as separate hypotheses.

## History and data rules

- Every supplemental feature uses the existing 273-ranking, 794-finalist-row model sample. These are observed ranked appearances, not the complete applicant pool or all unranked shortlists.
- All history is strictly earlier by calendar date. Same-day selections do not update one another. Multiple distinct projects on an earlier day remain separate appearances and can produce zero-day gaps.
- Unavailable spacing and elapsed-time values are zero with explicit availability flags. Three or more coincident events with a zero mean gap do not define a spacing CV.
- Five years means 5 × 365.25 days. With no appearances in that window, the smoothed conversion rate is 0.5.
- District keys use the reviewed municipal mapping and explicit regional-client names in the source project label. Regional clients are kept separate from their host municipalities. Abbreviations such as Spencer–East Brookfield RSD and its expanded name share a key. This is source-label resolution, not a reconstruction of every historical legal district boundary or merger; omitted regional identifiers can leave conservative under-matches.
- Nearby same-grade history uses the existing stored categories **elementary, middle and high**. Mixed, unknown and unspecified targets receive zero. Existing labels are not corrected in this test, to preserve comparison with the stored baseline.
- The nearby same-grade feature shares the baseline distance scale rather than adding a separate distance tuning dimension. The archive begins in 2007; earlier career histories are unobserved.
- The new feature audit records the client key, counts used to construct history, the earlier cluster endpoint and every supplemental feature. Original data and prior model outputs remain separate.

## Penalties, weights and validation

The baseline coefficients have ridge strength lambda; firm offsets have a separately tuned firm ridge. New terms receive **3 × lambda**, fixed in advance.

There are therefore **three penalty groups but only two independently tuned penalty strengths**. The multiplier is not tuned. No coefficient signs are forced. All numeric inputs and flags are standardized on training rows only, so the group penalties apply after scaling.

The combined model has **17 feature coefficients**: the original five plus twelve additions, alongside one offset per previously seen firm. For the 2026 test this is **17 + 81 = 98 fitted parameters**, compared with 86 for the baseline. Shrinkage limits their flexibility; nominal coefficient counts are not effective degrees of freedom.

Each variant independently retunes the original grid:
- Decay half-life: 2, 5, 10 years.
- Distance scale: 10, 25, 50 miles.
- Baseline feature ridge: 0.1, 0.3, 1, 3, 10, 30, 100.
- Firm ridge: 1, 3, 10, 30.

That is 252 settings per variant, selected using the four preceding observed years, each fit on its own earlier data. Outer tests cover 2014–2026. Coefficients remain fixed within each test year while earlier selections can update the history. Inner-fold loss computations are cached.

The baseline must reproduce the previous M2 + location losses on every ranking to absolute tolerance 1e-10. New fits use an analytic group-ridge gradient verified by finite differences, retry failed convergence once, and raise an error if still unsuccessful.

## Uncertainty

Positive gain means lower log loss than M2 + location on identical rankings. The ordinary intervals use 2,000 paired ranking-resampled draws, seed 20261020. Additional **simultaneous centered-bootstrap bands** use the 95th percentile of the maximum absolute centered bootstrap error across the six candidate comparisons in each window.

Those simultaneous bands address only the six comparisons in this experiment. They do not account for the entire earlier sequence of exploratory tests. Neither interval refits tuning or accounts for repeated-firm, district or temporal dependence. The two windows overlap and are not independent replications. Conclusions remain exploratory.


## Results

**Same-district experience has the lowest point-estimate loss, but none of the additions has a clearly resolved gain.** The finalist-timing block does not improve the point estimate in either window. This does not prove timing is irrelevant; it means these encodings and this archive have not demonstrated added predictive value.

| Window | Model | Rankings | Log loss | Gain vs baseline (ordinary 95% interval) | Simultaneous band |
| --- | --- | ---: | ---: | --- | --- |
| 2014-2026 | M2 + location | 174 | 0.9591 | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
| 2014-2026 | + Same-district finalist history | 174 | 0.9528 | 0.0063 [-0.0023, 0.0146] | [-0.0113, 0.0239] |
| 2014-2026 | + Recent finalist-to-win conversion | 174 | 0.9606 | -0.0014 [-0.0078, 0.0046] | [-0.0190, 0.0161] |
| 2014-2026 | + Win spacing | 174 | 0.9582 | 0.0010 [-0.0061, 0.0078] | [-0.0166, 0.0185] |
| 2014-2026 | + Nearby same-grade wins | 174 | 0.9664 | -0.0073 [-0.0177, 0.0032] | [-0.0249, 0.0103] |
| 2014-2026 | + Finalist timing | 174 | 0.9662 | -0.0070 [-0.0207, 0.0072] | [-0.0246, 0.0105] |
| 2014-2026 | + All additions | 174 | 0.9708 | -0.0117 [-0.0281, 0.0050] | [-0.0292, 0.0059] |
| 2019-2026 | M2 + location | 99 | 0.8919 | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
| 2019-2026 | + Same-district finalist history | 99 | 0.8785 | 0.0134 [-0.0020, 0.0278] | [-0.0125, 0.0393] |
| 2019-2026 | + Recent finalist-to-win conversion | 99 | 0.8929 | -0.0010 [-0.0114, 0.0091] | [-0.0269, 0.0248] |
| 2019-2026 | + Win spacing | 99 | 0.8894 | 0.0025 [-0.0098, 0.0144] | [-0.0233, 0.0284] |
| 2019-2026 | + Nearby same-grade wins | 99 | 0.9037 | -0.0118 [-0.0293, 0.0067] | [-0.0377, 0.0140] |
| 2019-2026 | + Finalist timing | 99 | 0.9030 | -0.0111 [-0.0328, 0.0108] | [-0.0369, 0.0148] |
| 2019-2026 | + All additions | 99 | 0.8963 | -0.0044 [-0.0267, 0.0204] | [-0.0303, 0.0215] |

On 99 recent rankings, same-district experience improves loss by **0.0134**, about **1.5%**, with ordinary interval **−0.0020 to +0.0278** and simultaneous band **−0.0125 to +0.0393**. It is promising as a hypothesis, not an established improvement. Win spacing has only a small point gain. Recent conversion, nearby same-grade wins, finalist timing and the full combination do not improve recent point estimates.

The 24,270 added-feature fits recorded in the diagnostics all converged; 0 required a retry. Baseline fits use the original solver and reproduce the stored baseline per ranking. No post-result feature or penalty search was run.

## Reproduce and outputs

```powershell
python scripts/build_finalist_patterns.py
python -m pytest
```

No new packages or downloads are needed. Outputs under `data/processed/finalist_patterns/`: the full supplemental-feature audit, per-ranking losses, yearly selected settings, optimizer diagnostics, ordinary and simultaneous paired summaries, and a metadata file recording input hashes, fixed definitions, grids and versions.

The README links this report. Earlier model outputs, the main pipeline and the dashboard are unchanged; these are research comparisons rather than a deployment of a new winner model.
