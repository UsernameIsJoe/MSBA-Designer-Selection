# Dated prior-project scope and scale: collection and first tests

Completed December 14, 2026. The corrected M2 + location reference remains unchanged. This is the first dated-snapshot portfolio test, not a complete reconstruction of each firm's experience or a test of the target's eventual design solution.

## New evidence

Four archived MSBA Project Overview Reports provide **1,363 project-status observations covering 644 distinct MSBA project IDs**. Rows reconcile to each report's declared total: 312 in December 2019, 310 in December 2022, 317 in June 2023 and 424 in December 2025. All programs are collected; model portfolio features use Core Program records only.

| Board meeting | Status observations | Scale records | Exact district/school matches |
| --- | --- | --- | --- |
| [December 11, 2019](https://www.massschoolbuildings.org/events-meetings/board-meetings/12-11-19/) | 312 | 39 | 38 |
| [December 21, 2022](https://www.massschoolbuildings.org/events-meetings/board-meetings/12-21-2022/) | 310 | 53 | 53 |
| [June 21, 2023](https://www.massschoolbuildings.org/events-meetings/board-meetings/6-21-2023/) | 317 | 51 | 50 |
| [December 12, 2025](https://www.massschoolbuildings.org/events-meetings/board-meetings/12-12-2025/) | 424 | 47 | 42 |

The 190 scale observations contain projected enrollment, reported floor area and total construction cost; **183 link uniquely to project IDs**. They are repeated observations, not 183 distinct projects. Seven unmatched rows are retained and excluded. No fuzzy school match is accepted. Normalization removes generic school words and punctuation; ambiguous matches fail the uniqueness gate. Geometry-based extraction separates the twelve status columns using headers and horizontal row boundaries. Blank scope remains unknown. IDs are stored with source page and snapshot. The scale tables come from the construction-status appendix; floor-area labels differ between the 2019 proposed-area column and later schematic-area columns, so these are coarse comparable magnitudes, not identical measurements.

The 2019 snapshot includes 67 new-construction/model-school records and 19 renovation/addition records. Records are observations of contracted/project experience at different phases, not necessarily completed buildings. The records do not establish occupied-school construction experience, responsibility for cost increases, design quality or all non-MSBA work.

## Date and identity rules

The original website posting dates are not established for every PDF. The primary test assumes a conservative **90-day delay after the associated board meeting** before any fact from a snapshot can be used. This is an explicit availability assumption, not proof of historical publication. Source URLs, hashes, board dates and retrieval times are stored in [sources.json](../data/processed/project_experience/sources.json). The collector refuses silently changed PDF vintages. Fit reproduction uses preserved extracted tables, even if remote URLs later change.

Every candidate row uses evidence dated strictly before its decision, deduplicated by MSBA project ID. A later snapshot cannot change earlier features. Earlier known scale/scope fields carry forward when a later status row omits them; field-level source snapshots are retained. Later known values supersede earlier ones only after their own availability cutoff. Designer IDs use existing resolution and reviewed spelling pools; joint-team IDs stay separate. A project is credited to its source-listed designer, not inferred from the winner of an unrelated ranking. The current target is excluded on exact district/school identity where present; no target scope, target eventual budget or target final enrollment is included in the design matrix.

Zero portfolio counts mean no matching project observed in these snapshots, not no real experience. Explicit scale-availability indicators separate absent scale evidence from small values. The project-count control helps distinguish portfolio quantity/source coverage from scope or scale, but cannot eliminate all missing-data bias. These pipeline snapshots omit some older projects and external work.

## Hypotheses tested

All are additions to corrected M2 + location:

- Portfolio quantity: log(1 + observed distinct earlier Core projects).
- Scope: portfolio quantity, known-scope quantity, separate log counts of new construction and renovation/addition projects.
- Enrollment: portfolio quantity, a known-value indicator and log(1 + largest observed enrollment / 1,000).
- Area: analogous largest observed area / 100,000 square feet.
- Budget: analogous largest observed nominal construction cost / $100m. No inflation adjustment or target-size similarity is claimed.
- All scope and scale inputs together.

These measure prior experience even while the target is considering both renovation and rebuilding. They differ from the earlier budget-similarity test, which used eventual target budgets. They do not measure target fit directly or claim that larger past projects imply better performance.

Models are independently tuned on the full existing half-life/distance/ridge/firm-ridge grid, nested on four earlier validation years; scaling uses training data only. Both ridge strengths are tuned; signs are unconstrained. All published choice sets remain intact, including firms without portfolio observations. Source-pooled identities and the reference sample are unchanged. Six challengers are compared against the reference, and scope/scale models additionally against the portfolio-count control. Paired 2,000-draw ranking-bootstrap intervals are exploratory; simultaneous bands cover six challengers within each window. Control contrasts are unadjusted. Repeated archive development and refitting uncertainty are not fully represented.

## Coverage and applicable window

Before 2020, the first snapshot is unavailable and these features are zero. In the 2020 annual fit, no training row yet has portfolio evidence, so the new coefficients cannot be learned. **2021–2026 (72 rankings)** is therefore the informative first test window; 2014–2026, 2019–2026 and 2020–2026 summaries are retained for comparison, not presented as 174 independent tests of the new information.

In 2021–2026, portfolio evidence covers 165/199 candidate rows; scale evidence covers 143/199. Coverage is uneven across years and firms. This is a first feasibility experiment with four snapshots, not enough evidence to conclude that richer experience data cannot help.

## Results

Lower loss is better. The recent 2019–2026 window includes years before the feature could be learned.

| Addition | 2021–2026 loss | Correct /72 | 2019–2026 loss | Correct /99 |
| --- | --- | --- | --- | --- |
| Reference | 0.8392 | 43 | 0.8892 | 53 |
| Portfolio count | 0.8493 | 42 | 0.8965 | 52 |
| Scope experience | 0.8827 | 40 | 0.9208 | 50 |
| Enrollment scale | 0.8637 | 42 | 0.9071 | 52 |
| Area scale | 0.8620 | 42 | 0.9058 | 52 |
| Construction-cost scale | 0.8660 | 42 | 0.9087 | 52 |
| All together | 0.8927 | 41 | 0.9281 | 51 |

No challenger improves point loss or favorite accuracy in the informative window. Adding everything is worse than the reference even under the six-comparison simultaneous loss band in that window; that remains exploratory, not a universal claim about experience. Retain the reference. Do not deploy these coarse portfolio maxima or pursue repeated penalty changes to rescue them. A better target-specific encoding would need broader dated requirements and consistent experience coverage.

## First prospective forecast

The official December 15 agenda lists JCJ Architecture and Jones Whitsett for John Ashley Elementary in West Springfield. A forecast was frozen on **December 14**, using the unchanged reference and refreshed histories through November 17: **Jones Whitsett 69.56%, JCJ 30.44%**. It is conditional on those two finalists. Actual outcome remains pending. The [record and workflow](../data/prospective/README.md) preserve probabilities, input hashes and official agenda/results snapshots; subsequent outcomes belong in a separate ledger. This is not an accuracy estimate and is not an automatic monitoring service.

## Reproduction

Run `python scripts/collect_project_experience.py` to restore/check the pinned-source extraction and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/build_project_experience.py` to reproduce the tests. Artifacts include the full inventory, scale joins, carried-forward evidence provenance, feature audit, yearly coverage, model settings, weights, predictions and all summary windows. The baseline must replay the stored corrected reference within 1e-7. New tests enforce availability, future exclusion, deduplication, carry-forward without backfilling, and exact-target exclusion.

Validation completed: **105 tests passed**. Baseline replay maximum absolute probability difference: **7.90e-12**. Frozen forecast integrity checks verify source/file hashes, normalized probabilities and pending outcomes.
