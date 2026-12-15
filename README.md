# MSBA Designer Selection Intelligence

Research platform for public Designer Selection Panel (DSP) results from the Massachusetts School Building Authority. It estimates which observable firm histories are associated with being ranked first among published finalists, checks those estimates against simple baselines, and keeps design quality, cost efficiency, and selection success as separate ideas.

The platform does not assume favoritism or misconduct. A low predicted probability is an unexpected model outcome, not a finding about the panel.

## Current research status

Last reviewed: **2026-12-15**. The research reference is **corrected M2 + location**:
a conditional logit with five numeric feature weights and a separate offset for each
previously seen firm. On the 99 rankings from 2019–2026 it has **0.8892 log loss and
53/99 correct favorites**. Results are exploratory after repeated development on this archive.

“Adopted” below means used for research comparisons. The main pipeline, stored legacy
predictions and dashboard still use their earlier specifications. The original-ID reference
is preserved; corrected inputs and predictions are in `data/processed/alias_sensitivity/`.

### What we currently use

| Adopted component | What it represents / how it is used | Evidence or implementation |
| --- | --- | --- |
| Log prior wins | log(1 + earlier rank-1 count) | [M0–M2 definitions](reports/11_walk_forward_models.md) |
| Log prior finalist appearances | log(1 + earlier appearances in the modeled ranked lists) | [M0–M2 definitions](reports/11_walk_forward_models.md) |
| Log prior same-grade wins | log(1 + earlier wins in the stored school category); unclassified types receive no grade-win credit | [M2 extensions](reports/13_m2_budget_location.md) |
| Recency-decayed wins | Earlier wins weighted by age; half-life selected inside inner validation | [M0–M2 definitions](reports/11_walk_forward_models.md) |
| Nearby wins | Earlier wins weighted by town-point distance; distance scale selected inside inner validation | [Budget/location study](reports/12_budget_location.md), [contribution study](reports/18_contribution_audit.md) |
| Firm effects | One ridge-pooled offset per firm observed in the training years; unseen firms receive zero | [M2 extensions](reports/13_m2_budget_location.md) |
| Two ridge penalties | Separate tuned strengths for the five numeric weights and the firm offsets | [M2 extensions](reports/13_m2_budget_location.md) |
| Corrected firm identities | Eight documented spelling/suffix pairs pooled; histories rebuilt from source tables; joint teams and ambiguous pairs kept separate | [Identity sensitivity](reports/17_alias_sensitivity.md); adopted for identity consistency, with no resolved performance gain |
| Within-list softmax | Convert scores to probabilities summing to one across the published finalists | [Choice-model implementation](src/msba_dsp/models/walk_forward.py) |
| Project–firm fit provenance rules | New inputs require dated sources, reviewed project/firm joins and explicit missingness; no fit feature adopted yet | [Source audit](reports/20_project_fit_sources.md), [RFS catalog and version controls](reports/25_rfs_collection.md), [evidence coding rules](data/processed/rfs/pilot/README.md) |
| Temporal validation and training-only scaling | Nested walk-forward; train before each test year, tune on earlier folds; no same-day history updates; first prospective forecast frozen December 14 | [Validation and diagnostics](reports/16_model_diagnostics.md), [prospective record](data/prospective/README.md) |

### What we have tried

These are experiment decisions, not an automatic ranking by rounded loss. Identity mappings,
feature scales and validation settings differ between some studies; use each linked report
for its matched comparisons. No unresolved point gain alone promotes a model.

| Experiment / candidate | Finding | Current decision | Report |
| --- | --- | --- | --- |
| Equal chance, prior-win and same-grade baselines; shrunk win rate | Reference forecasts for judging added value | Keep as benchmarks | [11](reports/11_walk_forward_models.md), [16](reports/16_model_diagnostics.md) |
| Original conditional-logit and penalized firm-effect specifications, refit yearly | Historical specifications compared with newer regularized models | Historical benchmarks; legacy pipeline remains separate | [11](reports/11_walk_forward_models.md) |
| M0: prior wins only | Competitive simple regularized model | Benchmark | [11](reports/11_walk_forward_models.md) |
| M1: wins, finalist appearances, grade wins and recency | Predictive history signal; gains over simpler alternatives unresolved | Comparison model | [11](reports/11_walk_forward_models.md) |
| M2: M1 plus firm effects | Strong recent point estimate | Foundation of research reference | [11](reports/11_walk_forward_models.md), [13](reports/13_m2_budget_location.md) |
| Budget similarity, added to M0 or M2 | No resolved additional benefit; target budgets are retrospective | Excluded from current reference | [12](reports/12_budget_location.md), [13](reports/13_m2_budget_location.md) |
| Nearby wins, added to M0 or M2 | Most promising geographic addition; largest adverse point effect when removed from corrected full model | Included | [12](reports/12_budget_location.md), [13](reports/13_m2_budget_location.md), [18](reports/18_contribution_audit.md) |
| Same-district finalist experience | Small, unresolved point gain on original IDs | Challenger, not adopted | [15](reports/15_finalist_patterns.md) |
| Recent finalist-to-win conversion | No clear improvement | Excluded | [15](reports/15_finalist_patterns.md) |
| Win-spacing variability | Small, unresolved point gain | Excluded | [15](reports/15_finalist_patterns.md) |
| Nearby same-grade wins | No clear improvement | Excluded | [15](reports/15_finalist_patterns.md) |
| Finalist gap variability, recency, clustering and cluster-to-selection time | Tested timing block did not improve point loss | Excluded | [15](reports/15_finalist_patterns.md) |
| All proposed history/timing additions together | No improvement over reference | Excluded | [15](reports/15_finalist_patterns.md) |
| Stronger shrinkage for added features (3 × baseline feature ridge) | Used in the history/timing tests; did not establish a superior extended model | Experimental setting only; current reference retains its two tuned ridge strengths | [15](reports/15_finalist_patterns.md) |
| Small 4/8-unit listwise MLP plus firm effects | No improvement over regression or its input-matched linear control in the quick test | Excluded | [14](reports/14_mlp_benchmark.md) |
| Documented firm-name pooling, fixed settings and independently retuned | Repairs histories; recent loss 0.892 → 0.889, favorites 52 → 53/99; gain unresolved and longer-window loss slightly worse | Corrected identities adopted for research; original reference preserved | [17](reports/17_alias_sensitivity.md) |
| Three model levels: wins + location; full history without firm effects; full model | Corrected recent loss 0.894 / 0.890 / 0.889; correct favorites 47 / 49 / 53 | Full reference retained; no clearly superior simpler alternative | [18](reports/18_contribution_audit.md) |
| Individual removal of each of the five numeric features | No removal has a clear adjusted loss advantage; remaining history features can substitute for one another | Retain current feature set pending stronger evidence | [18](reports/18_contribution_audit.md) |
| Accuracy, Brier, calibration and annual-stability diagnostics | Historical edge over chance; average confidence broadly consistent with accuracy; small calibration cohorts | Ongoing evaluation protocol, not additional inputs | [16](reports/16_model_diagnostics.md) |
| Target RFS collection | 27 RFS documents, 9 addenda, 4 notices across 32 projects; provisional RFS links to 22/99 recent cases | Collected; six main drafts/review flags, issue/addenda verification pending; eight-file coding pilot completed; no fit model trained | [25](reports/25_rfs_collection.md) |
| Target-requirement coding pilot: eight existing RFSs | Useful scale/scenario differences; earlier scale values for 15/22 finalist rows, complete for 4/8 competitions; specialist firm-history labels absent | Feasibility audit only; code remaining collected RFSs, keep downloads paused; no fit feature adopted | [26](reports/26_rfs_coding_pilot.md) |
| Dated prior-project scope and scale | Four MSBA snapshots: 644 distinct projects, 183 scale links; six extensions tested. Informative 2021–2026 reference loss 0.8392 vs scope 0.8827, enrollment 0.8637, area 0.8620, cost 0.8660 | None adopted. Sparse snapshots and board-date +90-day availability assumption; preserve the reference | [24](reports/24_prior_project_experience.md) |
| Recent wins/finals × staff scale, with main-effect controls | Nine challengers tested; all worsen recent loss vs 0.8892 reference. Wins × size: 0.8996; finals × size: 0.8939 | No addition adopted. Size tests use current profiles retrospectively; historical-staff primary remains pending | [22](reports/22_capacity_proxy_test_plan.md), [23](reports/23_capacity_proxy_results.md) |
| Selection-process / missing-input review | Identified workload, assigned team, delivery performance and possible pre-interview application support; historical availability unverified | Candidate collection priorities only; no feature trained | [21](reports/21_selection_process_feature_review.md) |
| Project–firm fit source audit | Recurring MSBA status tables plus distributed district briefs/applications; 312/312 IDs recovered from one 2019 report; four-project brief check | Source inventory proceeds; no model feature or gain established | [20](reports/20_project_fit_sources.md) |
| Close/confident/shared-error and score-contribution analysis | 43/46 recent errors shared across three model levels; 31 actual winners rank second | Guides the next data investigation; no new model promoted | [19](reports/19_error_audit.md) |

Legacy gradient boosting and Plackett–Luce ratings remain documented under
[Legacy pipeline models](#legacy-pipeline-models). They were not rerun as part of the
December MLP and corrected-identity experiments.

### Ongoing investigation: dated project–firm fit

Continue assessing whether contemporaneous project briefs and earlier project records can
measure how each firm's experience matches the target project's requirements. Candidate
dimensions include renovation/occupied-site constraints, project scale, and specialized
educational facilities. Every target requirement and prior experience claim needs a source
and a date establishing availability before selection. Later schematic scope and present-day
portfolio descriptions do not, by themselves, establish what was known then.

The [first dated-portfolio collection and tests](reports/24_prior_project_experience.md) extend
the source audit to four snapshots, 644 distinct project IDs and 183 linked scale observations.
Prior new-build/renovation experience and maximum observed enrollment, floor area and
construction cost were tested without eventual target values. None improved performance;
**no portfolio feature is adopted**. The [RFS collection](reports/25_rfs_collection.md) now provides
27 main RFS documents plus addenda/notices for target-requirement review; six main files
have draft/review flags and all require issue/publication checks before modeling.
The [eight-RFS coding pilot](reports/26_rfs_coding_pilot.md) confirms useful target distinctions,
but paired scale history is complete for only four pilot competitions. Downloads are paused;
next is structured coding of the remaining collected RFSs and verification of useful paired cases.
No new fit feature has been trained or adopted.
Source coverage is partial and exact original posting dates
remain unverified; tests assume a 90-day delay after each board meeting.

A [prospective prediction record](data/prospective/README.md) now preserves the December 14
forecast for West Springfield's December 15 John Ashley interviews. Outcomes will be recorded
separately. Refreshed history is isolated from the frozen research evaluation sample.

See also the [selection-process review](reports/21_selection_process_feature_review.md) for missing
inputs, prediction-stage distinctions and collection priorities. Prior renovation/new-build
experience remains a valid candidate even when the target solution is undecided.

The [capacity-proxy tests](reports/23_capacity_proxy_results.md) retain main effects and
compare nine additions against the corrected reference. Recent-activity-only tests use dated
outcomes; staff-dependent tests use current profiles as retrospective sensitivities. None
improves recent point loss. The historical-staff primary test in [Report 22](reports/22_capacity_proxy_test_plan.md)
remains pending broader staffing coverage. No capacity-proxy feature is adopted.

### Keeping these tables current

These two tables are the research decision log. Every completed experiment, adoption,
rejection, new benchmark or reference-data change must update them **in the same commit**
as its report/results. Record the evidence link and uncertainty, distinguish proposed work
from tested work, and keep research-reference changes separate from pipeline/dashboard
deployment. Update the review date and reference metrics when the reference changes.
Repository instructions in [AGENTS.md](AGENTS.md) repeat this requirement for future work.

## What is estimated

The question that this archive can answer is: **given the firms the DSP published as finalists or as a ranked set, which firm was placed first?**

It does not estimate the probability of being shortlisted from the full applicant pool. Historical pages usually omit firms that were not advanced. Individual panelist votes are not published and are not invented. Architectural design quality is not directly measured. The linked designer construction cost chart is not in this snapshot, so cost performance is not scored. Schematic-design costs would also be known only after selection.

## Sources

Official pages and the local snapshots are listed in `src/msba_dsp/ingestion/sources.py` and hashed into `data/manifests/sources.csv` when the pipeline runs.

Included snapshots:

- DSP result pages for 2007–2009, 2010–2014, 2015–2018, and 2019–2024.
- The 2025–2026 DSP meeting result chart (applicants, shortlists, ranks, and preselection cost ranges).
- The January 2026 procedures PDF and the public process page, used to describe the stated criteria. They are not result tables.

Not included, and therefore not used in a model:

- Designer construction cost chart (PDF and Tableau); the separate schematic project budgets are now included for the retrospective budget/location study.
- Other capital-planning project and cost portals. The five schematic cost PDFs used by the December study are saved under `data/raw/costs/`.
- Firm websites, headquarters, or marketing claims. Present-day company profiles are stored in `data/reference/firm_company.csv` and are not covariates in the winner model.

## Run

```powershell
python -m pip install -e ".[dev]"
python run_pipeline.py
python -m pytest
```

`MSBA_BOOTSTRAP` controls the number of competition-resampled draws (default 40). `MSBA_SEED` defaults to `20261020`.

The pipeline rereads the local HTML and Excel snapshots, writes processed tables and `data/processed/msba_dsp.sqlite`, writes `reports/`, and refreshes `dashboard/platform.js`.

Open the dashboard with a local server so the browser can load the scripts:

```powershell
python -m http.server 8765 --directory dashboard
```

Then open `http://127.0.0.1:8765/`.

## How the sample is built

A competition enters the winner model only when the publication lists at least two firms and exactly one top-ranked firm. Repair pools, informational interviews, and unranked shortlists are stored and are not treated as wins.

When a page says a list is a ranking but prints bullets instead of numerals, rank follows the published order and the row is flagged `published_list_order`.

Firm names lose only case, accents, punctuation, and legal suffixes automatically. Further matches are an explicit reviewed list in `src/msba_dsp/processing/names.py`. Joint ventures and “in association with” lines keep their own identifiers. The alias audit is `data/processed/firm_alias_audit.csv`.

Experience variables use earlier calendar dates only. Two selections on the same day do not update each other. A firm with no earlier row is an archive newcomer, not necessarily a new practice. The archive starts in 2007.

## Nested walk-forward update (December 2026)

Run `python scripts/build_walk_forward.py` to reproduce the supplied M0–M2 experiment.
See [the comparison and pending feature experiment](reports/11_walk_forward_models.md).
Results are in `data/processed/walk_forward/`. All three tuned models beat equal chance
in both test windows; their recent advantage over the shrunk-rate baseline is unresolved.
The legacy pipeline, stored predictions, and dashboard retain their original specifications.

## Budget and location tests (December 2026)

[Budget/location results and coverage](reports/12_budget_location.md): 269 schematic budgets
extracted, 171 of 273 rankings matched, and all rankings mapped to Census town points.
Nearby-win history improves M0 in both walk-forward windows; budget similarity remains
unresolved and uses retrospective project sizes.

[M2 extensions](reports/13_m2_budget_location.md) retain M2’s full history features and firm
effects. M2 + location reaches 0.892 loss on 2019–2026, versus M2’s 0.930; the paired recent
gain interval includes zero. Run `python scripts/build_m2_budget_location.py` to reproduce.

Run `python scripts/build_budget_location.py` to rebuild the M0-based tests from the saved data.
PDF parsing additionally needs `python -m pip install -e ".[research]"`.

## Quick MLP test (December 2026)

[Small MLP benchmark](reports/14_mlp_benchmark.md): a 4/8-unit listwise MLP with history,
location and firm effects reaches 0.914 loss on 2019–2026, versus 0.892 for M2 + location
and 0.904 for a linear control with identical fixed inputs. Paired differences are unresolved.
Run `python scripts/build_mlp_benchmark.py` to reproduce.

## Finalist timing and history additions (December 2026)

[Finalist-pattern comparisons](reports/15_finalist_patterns.md) test same-district experience,
recent conversion, win spacing, nearby same-grade wins, and finalist timing individually
and together. Same-district history has the best recent point estimate (0.879 versus 0.892
for M2 + location), but its gain interval includes zero. Finalist timing reaches 0.903.
Run `python scripts/build_finalist_patterns.py` to reproduce.

## Frozen-model evaluation (December 2026)

[Evaluation and diagnosis](reports/16_model_diagnostics.md) reconstructs the frozen M2 +
location probabilities and checks accuracy, calibration, annual stability and costly errors.
On 99 recent rankings, favorites win 52/99 (52.5%) against a 36.9% chance expectation.
The firm-name sensitivity test is now complete in Report 17;
the original reference model remains frozen. Run `python scripts/build_model_diagnostics.py`.

## Firm-name pooling sensitivity (December 2026)

[Documented spelling-pair retest](reports/17_alias_sensitivity.md) rebuilds histories from
source tables under eight reviewed pairs. Recent loss moves from 0.892 to 0.889 and
favorites from 52/99 to 53/99, but the gain interval includes zero and the longer-window
loss is slightly worse. Corrected data and results are separate from the frozen reference.
Run `python scripts/build_alias_sensitivity.py`.

## Contributions and error analysis (December 2026)

[Contribution study](reports/18_contribution_audit.md) compares three model levels and
five individual feature removals on corrected identities. No simpler variant shows a
clear adjusted advantage, so the predeclared gate proceeds to [error analysis](reports/19_error_audit.md).
Of 46 recent errors, 43 are shared by all three levels; 31 actual winners rank second.
Run `python scripts/build_contribution_audit.py`, then `python scripts/build_error_audit.py`.

## Legacy pipeline models

| Model | Role |
| --- | --- |
| Equal probability, prior wins, grade wins, shrunk win rate | Baselines |
| Conditional logit | Legacy interpretable model. Probabilities sum to one inside each choice set. |
| Penalized firm effects | Partial pooling. A residual after experience covariates, not a quality score. |
| Choice-set-normalized gradient boosting | Nonlinear check. Importance is not causal. |
| Plackett-Luce rating | Historical selection strength when firms meet. Walk-forward ratings use only earlier years. |

The following validation and metric conventions describe the legacy pipeline. Its out-of-sample scores for 2019 onward are fit on competitions through 2018. The project does not use a random split across time. Top-choice accuracy requires a unique favorite, so an equal-probability baseline scores zero on that metric. Log loss is the measure that compares it with the other models.

Project-level facts such as year or grade do not, by themselves, choose a winner. They enter only through interactions with a firm attribute.

## Reports

- `reports/source_inventory.md` — what each source can and cannot support.
- `reports/data_quality.md` — counts, rank rules, and exclusions.
- `reports/research_report.md` — metrics, coefficients, and hypothesis results. Generated by the pipeline, not written in advance.
- `reports/00_research_audit.md` — Stage 0 audit of the sample, leakage checks, and the stored model results.
- `reports/01_market_structure.md` — Phase 1 description of concentration, persistence, and field size.
- `reports/02_firm_characteristics.md` — Phase 2 comparison of present-day staff size, headquarters, and firm age inside finalist lists.
- `reports/03_incumbency_specialization.md` — Phase 3 comparison of earlier rank-1 results and same-type experience.
- `reports/04_selection_stages.md` — Phase 4 conversion from the 2025–2026 applicant lists to interview lists and rank 1.
- `reports/05_panel_history.md` — Phase 5 audit of the inferred panel snapshots and the published rankings in the years each snapshot covers.
- `reports/06_project_performance.md` — Phase 6 feasibility of using public cost files as a performance history.
- `reports/07_local_contrasts.md` — district incumbents, the 2025–2026 cost band, and the near-duplicate spelling recount.
- `reports/08_arrowstreet.md` — Arrowstreet’s rank-1 results against the seats it held, and against firms with a similar number of lists.
- `reports/09_price_calibration.md` — a within-list price from earlier rank-1 counts, its calibration, and a walk-forward exponent.
- `reports/19_error_audit.md` — gated close/confident/shared-error investigation and score contrasts.
- `reports/18_contribution_audit.md` — corrected-data model levels, individual ablations and the analysis decision gate.
- `reports/17_alias_sensitivity.md` — documented name pooling with rebuilt histories, fixed-setting and retuned comparisons.
- `reports/16_model_diagnostics.md` — frozen-model accuracy, calibration, stability, error audit and selected follow-up experiment.
- `reports/15_finalist_patterns.md` — four history additions and finalist timing, with paired uncertainty and stronger shrinkage for new terms.
- `reports/14_mlp_benchmark.md` — small MLP versus M2 + location and an input-matched linear control.
- `reports/13_m2_budget_location.md` — budget and location additions to the full M2, with paired comparisons.
- `reports/12_budget_location.md` — budget-size and nearby-win ablations, matching coverage, timing rules, and reproducible outputs.
- `reports/10_weight_dial.md` — how far the history weights should be turned up from an equal chance.
- `reports/MSBA_RESEARCH_SYNTHESIS.md` — findings from Phases 1 through 6, the later contrasts, and the price note, with what the files leave open.

## Findings so far

Stage 0 through Phase 6 are complete. The synthesis is `reports/MSBA_RESEARCH_SYNTHESIS.md`. Rank 1 remains a published panel order, not a signed contract, and an unexplained pattern is not a finding about favoritism or design quality.

The winner-model sample reproduces as 273 multi-firm rankings, 794 finalist rows, and 82 firms, from 2007-08-07 through 2026-09-22. Forty-two firms rank first at least once. The rank-1 Herfindahl index is 0.045, the effective number of winners is about 22, and the five most frequent rank-1 firms account for 35% of rankings (bootstrap interval 32% to 42%). Finalist appearances are at least as spread out. After 2011, about nine in ten rank-1 results go to a firm that had already ranked first in this archive. That persistence is descriptive. The existing winner model still finds the out-of-sample case for prior wins inconclusive, because the experience logit does not beat an equal-probability forecast on 2019–2026 competitions.

The robust change in market structure is the length of the list. Three-firm rankings are 85% of the sample. Two-firm rankings rise from 7 of 138 competitions in 2009–2016 to 23 of 101 in 2018–2025. A decline in five-year winner concentration is the direction of the point estimates and is not resolved by the bootstrap.

Company staff size and office location are 2026 research fields. They are not in the winner model. Among finalists with a verified staff band, the firm in the highest current band is rank 1 about as often as chance (gap −2.8 points, interval −11 to +6). Age at selection, from a recorded founding year, is likewise flat. Boston-city headquarters rank first less often than their share of located finalists, and other Massachusetts headquarters rank first more often, but that gap includes zero once Cambridge and Somerville are grouped with Boston.

From 2012, in lists that contain both a firm with an earlier rank-1 result in this archive and a firm without one, the firms that already have one take the top place 17 points more often than their share of the field (interval 8 to 26). The rate on a later appearance is about 20% with no earlier rank-1 result and about 38% with three or more. That is an association across appearances, not a demonstration that the first result caused the later ones. On 93 known-type competitions from 2019 on, a shrunk rank-1 rate beats an equal chance by a small margin. Adding same-type wins, wins from the previous five years, or present-day staff and headquarters does not improve the forecast by a margin the test set resolves. School type here corrects the stored labels: Middleborough High School is a high school, and a vocational technical high school is vocational. Names that do not state a grade stay unclassified.

The 2025–2026 chart is the first source that lists applicants who were not interviewed. On 27 projects the median applicant pool is 5 and the median interview list is 3. Every completed ranking is a list of two or three firms. Firms with three or more earlier rank-1 results are interviewed on 57 of 92 applications (62%, interval 54% to 71%), and firms with none on 13 of 38 (34%, 22% to 49%). That gap shows up in the pre-interview number: a number of 1 or 2 is almost always interviewed, and a firm with no number rarely is. Historical HTML lists are interview lists, not applicant pools, so this cut is not estimated for 2007–2024. Same-type experience, 2026 staff size, and a Boston address do not mark a separate stage in this chart.

The inferred DSP roster is five carried snapshots, not a ballot and not an attendance record. The October 2026 roster page lists 18 names. The process page describes 13 appointed members plus three unnamed local members, and the roster page does not say which 13 of the 18 vote. Three named people appear on both the 2018 snapshot and the 2026 page. During the years covered by the 2013 snapshot, 4 of 79 rankings are two-firm lists. During the years covered by the 2018 snapshot, 20 of 88 are two-firm lists (23%, interval 15% to 32%). That difference is 17.7 points (8.2 to 28.2). The 2018 snapshot is the uncertain one: it may include staff, and it does not name a chair. Firms that already have a rank-1 result in this archive take the top place at a similar rate in every window.

The public designer cost chart is a one-page graphic of average schematic direct-building cost per square foot. The dollar value for each firm is a drawn line, not a number in the text. The capital-planning sheets have project columns, and the current schematic files are labeled as of the June 2026 Board meeting, with a warning that bids and amendments can change the figures. A schematic budget exists only after the designer was selected for that project. Four rankings in the model sample are dated after that June 2026 label. No performance model was fit. The preselection cost range already on the 2025–2026 meeting chart is a project-size band, not a record of how an earlier school turned out.

The stored logit uses its history weights at full strength and, on the rankings from 2019 on, loses to an equal chance. A dial fit through 2015 and set on 2016–2018 finds two settings that do beat an equal chance on that later window: same-grade wins, and the four history items used at half strength. Scoring a firm on how often it has been a finalist makes the forecast worse. The extra adjustments for list length, year, and high school do not earn a place. Detail is in `reports/10_weight_dial.md`.

From 2012, 185 of 204 rankings have a single firm with strictly the most earlier rank-1 results. That firm is placed first on 94 of them, 15.1 points above its share of the seats (8.0 to 21.9). Turning the same counts into a proportional price overstates the favorite: finalists priced under 20% are placed first 22.9% of the time, and finalists priced from 50% to 65% are placed first 41.3% of the time. An exponent of 0.35, chosen on 2012–2018 only, beats an equal chance on the 99 rankings from 2019 on by 0.064 log-loss points (0.016 to 0.111). The proportional price does not. The softer price's edge over the stored shrunk win rate includes zero. Detail is in `reports/09_price_calibration.md`.

Rebuild the market tables with `python scripts/build_market_structure.py`, the firm-characteristic tables with `python scripts/build_firm_characteristics.py`, the incumbency tables with `python scripts/build_incumbency.py`, the stage tables with `python scripts/build_selection_stages.py`, the panel-snapshot tables with `python scripts/build_panel_history.py`, the price tables with `python scripts/build_price_calibration.py`, and the weight dial with `python scripts/build_weight_dial.py`. The pipeline command above still refits the winner models and refreshes `reports/research_report.md`. The dashboard was left as the winner-model terminal from the 2026-10-20 pipeline run.

## Layout

```text
data/raw/            public snapshots
data/reference/      DSP procedures, landing page, and company profiles
data/processed/      research tables, market-structure outputs, and SQLite
data/manifests/      source hashes
src/msba_dsp/        ingestion, resolution, models, market structure, firm characteristics, incumbency, selection stages, and panel snapshots
dashboard/           research terminal
reports/             audit through panel snapshots, cost feasibility, synthesis, and generated model notes
tests/               name resolution, leakage, choice probabilities, market structure, firm attributes, incumbency, selection stages, and panel snapshots
```

## Updating

Add a new MSBA result snapshot under `data/raw`, point `src/msba_dsp/ingestion/sources.py` at it, and rerun `python run_pipeline.py`. Keep the previous file if you replace a page, and let the manifest record the new hash. Do not fill missing votes, costs, or firm attributes by hand inside the model tables.
