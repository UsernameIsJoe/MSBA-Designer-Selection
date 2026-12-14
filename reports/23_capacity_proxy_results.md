# Capacity/activity proxy tests

Run 2026-12-14. Scope: recent wins, recent finalist frequency, current staff-size categories, their main effects and their interactions. The earlier finalist-spacing/clustering experiment remains documented in Report 15; this run adds activity-by-scale interactions rather than claiming to retest every conceivable timing representation. No new MLP or hard-to-access PM/workload inputs were invented.

## Evidence status

**Recent-activity-only extensions use strictly prior outcomes. Staff-dependent extensions are retrospective sensitivities using 2026/latest-available profiles.** They are not valid historical office-capacity forecasts, are not adopted and cannot justify a deployment change. The historical-staffing primary test in Report 22 remains pending coverage. The user requested proceeding with the proposed tests; this sensitivity answers what the existing proxy data suggest without misrepresenting those data as historical knowledge.

Four dated application staffing observations from a single Reading competition cannot support temporal training. They were not propagated into earlier years or mixed into the current-profile analysis. Current firm size is not necessarily local office size, available project-team capacity or school-design staff. Size main effects can overlap firm offsets and do not identify a causal capacity effect.

## Comparisons and methods

Corrected M2 + location is the reference. The numerical baseline is independently replayed and checked against the stored corrected predictions. Every variant has independently tuned half-life, distance scale, feature ridge and firm ridge using the same full grid and nested four-year-inner walk-forward protocol as the reference. All numeric columns, including interactions, are standardized on training data only; both ridge strengths are independently selected. There is no imposed sign or extra hand-selected capacity penalty.

Recent activity is log(1 + outcomes in the preceding three years). Counts use corrected firm identities, strictly earlier dates, a 3×365.25-day window and exclude same-day outcomes. Finalist frequency measures appearances in modeled ranked lists, not all applications or pursuit hours. Recent wins represent incoming commitments imperfectly, not actual active workload.

Verified present-day staff entries are mapped through existing reviewed identity pools. Conflicting pooled bands cause a failure. Bands are 11–50, 51–200 and 201+; unknown has its own indicator. Unknown-by-activity interactions permit a separate activity association for missing size, rather than forcing those firms to behave as small firms. Such terms may capture data availability rather than capacity.

Ten variants are evaluated: reference; recent wins; recent finals; size; wins+size main effects; wins×size with main effects; finals+size main effects; finals×size with main effects; both activities+size main effects; both activity×size interactions with main effects. Interaction gains must be assessed against their corresponding main-effects control, not just the reference. Added numeric coefficients range from one to eleven; the reference has five numeric weights plus firm offsets. The largest extension therefore has sixteen numeric weights plus firm offsets, still two tuned ridge strengths.

No firm or finalist is removed from a choice set. All 174 outer rankings (2014–2026) and the 99-ranking recent subset (2019–2026) are scored. Current size is known for all finalists in 104 and 63 of those rankings, respectively. The complete-size cohort uses the same globally trained model predictions; it is not a separate complete-case refit. Cohort restriction can select a different competition mix and does not fix the retrospective staffing problem.

Uncertainty uses 2,000 paired ranking bootstrap draws on stored predictions. Simultaneous loss-gain bands cover nine challengers within each window/cohort. Point intervals for the three interaction-versus-main-effect contrasts are unadjusted and descriptive. No interval accounts fully for repeated model development, dependent firm histories or retuning uncertainty. The two windows overlap.

## Results

Lower log loss is better. Correct favorites are counts, with tie-aware credit. All size-containing rows are retrospective.

| Variant | 2014–2026 loss | Correct /174 | 2019–2026 loss | Correct /99 | Recent loss gain vs reference, 95% interval |
| --- | --- | --- | --- | --- | --- |
| Current reference | 0.9603 | 87 | 0.8892 | 53 | +0.0000 [+0.0000, +0.0000] |
| Recent wins | 0.9657 | 88 | 0.8932 | 54 | -0.0040 [-0.0167, +0.0084] |
| Recent finalist frequency | 0.9640 | 89 | 0.8932 | 53 | -0.0041 [-0.0182, +0.0096] |
| Staff size | 0.9652 | 86 | 0.8985 | 53 | -0.0093 [-0.0330, +0.0173] |
| Wins + size: main effects | 0.9649 | 88 | 0.8985 | 53 | -0.0093 [-0.0330, +0.0161] |
| Wins × size, with main effects | 0.9641 | 90 | 0.8996 | 53 | -0.0105 [-0.0371, +0.0169] |
| Finals + size: main effects | 0.9653 | 88 | 0.8960 | 54 | -0.0068 [-0.0310, +0.0187] |
| Finals × size, with main effects | 0.9629 | 89 | 0.8939 | 53 | -0.0047 [-0.0310, +0.0233] |
| Both activities + size: main effects | 0.9709 | 90 | 0.9093 | 54 | -0.0201 [-0.0474, +0.0084] |
| Both activities × size, with main effects | 0.9669 | 90 | 0.9021 | 53 | -0.0130 [-0.0421, +0.0159] |

Positive gain means lower loss than the reference. None of the nine challengers improves recent point loss; none has a positive simultaneous lower gain bound.

### Do interactions add anything beyond their main effects?

| Recent interaction | Loss gain vs main-effects control | Unadjusted 95% interval |
| --- | --- | --- |
| Wins × size, with main effects | -0.0011 | [-0.0196, +0.0167] |
| Finals × size, with main effects | +0.0021 | [-0.0125, +0.0167] |
| Both activities × size, with main effects | +0.0072 | [-0.0194, +0.0354] |

The wins-by-size interaction has worse point loss than its main-effects control. The finalist and combined interactions recover some of the loss introduced by their main effects, but do not beat the reference; their intervals include zero. No interaction gain is established.

### Complete current-size lists

On the 63 recent lists with known current size for every finalist, the reference has loss **0.8937** and **33/63** correct favorites. Wins-by-size has loss **0.9161**, **32/63**; finals-by-size has **0.8943**, **32/63**; combined interactions have **0.9093**, **34/63**. Restricting to fully covered lists does not reveal an improvement in recent loss. These remain retrospective and use the global fits, as described above.

## Decision and interpretation

Retain corrected M2 + location. The tested activity proxies add little beyond existing win/finalist/recency history. Current size and its tested interactions do not provide an encouraging signal in this experiment. That is evidence against these particular encodings with these data, not proof that organizational capacity or project-team quality is irrelevant. Do not add a stronger penalty solely to chase these results; ridge strengths were already tuned.

Recent wins, finals+size main effects, and the combined main-effects model each get 54/99 favorites correct versus 53/99 for the reference, while worsening log loss. These are not established accuracy gains, and none is promoted on a one-case difference. The strongest next distinction is whether better dated experience data offer new information, rather than repeatedly modifying correlated activity proxies.

## Reproduction and checks

Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/build_capacity_proxy.py`. [Artifacts](../data/processed/capacity_proxy/run_metadata.json) include input hashes, full search grid, coefficient counts, all chosen settings, per-ranking predictions/losses, yearly scores, coverage and simultaneous intervals. Baseline replay maximum absolute probability difference is **7.90e-12** against stored corrected predictions. Full test suite: **100 passed**. New tests check same-day/future exclusion, explicit unknown size without deleting alternatives, pooled-band disagreement rejection and main-effect retention.
