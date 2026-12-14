# Error analysis following the contribution study

Completed 2026-12-14. The [Report 18](18_contribution_audit.md) gate did not identify a clearly superior simpler model, so this analysis proceeded automatically as requested. It examines the **corrected full M2 + location** reference, not the best-looking post-hoc ablation. No additional model tuning or feature experiment was run during this error investigation.

## Main findings

- There are **46 errors among 99 recent rankings**. The forecasts themselves imply approximately **44.5 expected errors** from summing (1 − favorite probability), so the total error count is broadly compatible with the forecast uncertainty.
- **43/46 errors are shared** by the full, simple, and no-firm-effects model levels. The simple model repairs two full-model errors, and the no-firm-effects model repairs two; their union repairs three. This weakens the idea that deleting complexity alone will repair most mistakes, but does not prove that no better model or weighting exists.
- In **31/46 errors**, the actual winner is second by probability; in 15 it is third. Overall top-two coverage is **84/99 (84.8%)**, versus **73/99 (73.7%) expected by choosing two firms at random** on these field sizes. Top-two coverage is not winner accuracy. Ties at the second-place boundary receive fractional credit.
- The seven errors on favorites above 60% probability are not evidence of a general high-confidence failure: that cohort wins **24/31 (77.4%)**, with average confidence **69.8%**. Expected errors there are about 9.4, versus seven observed. This is a small descriptive cohort, not a validated forecasting policy.

## Error cohorts

The two diagnostic thresholds were fixed in code before this completed analysis: a top-two probability gap of at most **10 percentage points** is “close,” and favorite probability at least **60%** is “high confidence.” They are not selected to maximize reported accuracy.

| Recent cohort | Rankings | Errors | Accuracy | Mean favorite probability | Expected errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Not: Top-two gap ≤10 points | 76 | 30 | 60.5% | 59.2% | 31.0 |
| Top-two gap ≤10 points | 23 | 16 | 30.4% | 41.1% | 13.5 |
| Not: Favorite probability ≥60% | 68 | 39 | 42.6% | 48.2% | 35.2 |
| Favorite probability ≥60% | 31 | 7 | 77.4% | 69.8% | 9.4 |
| Not: At least one unseen firm | 83 | 35 | 57.8% | 55.2% | 37.2 |
| At least one unseen firm | 16 | 11 | 31.2% | 53.8% | 7.4 |

**Close contests need careful interpretation.** Among their 16 errors, the actual winner is second in ten and third in six. Simply swapping the top two cannot repair all of them. The apparent 30.4% accuracy of the close group is based on only 23 rankings.

**Unseen-firm lists remain a weak area:** five correct out of 16, and loss 1.1288 versus equal-chance loss 1.1166. Only five of their eleven errors actually have an unseen winner. This is not a clean demonstration that the model only undervalues newcomers; unfamiliar-field status can overlap with other project and list differences. The cohort is small and exploratory.

All subgroup findings are descriptive, overlap, and are unadjusted for multiple comparisons. There is no new causal attribution or performance guarantee for future confidence thresholds.

## Why the model favored the wrong firm

For every error, the audit decomposes log(probability of favorite / probability of actual winner). Each numeric contribution is the fitted standardized coefficient times the feature difference; the residual is the firm-effect difference. All terms sum to the observed log odds. The annual corrected-model replay matches stored probabilities within 1e-7; the maximum discrepancy is recorded in metadata.

Positive terms favor the predicted firm over the actual winner. This is an explanation of the scoring rule, not evidence that the feature caused the panel decision or should be removed.

| Largest favorite-favoring score component | Recent error cases |
| --- | ---: |
| nearby_wins | 21 |
| firm_effect_difference | 10 |
| log_grade_wins | 7 |
| decayed_wins | 4 |
| log_wins | 3 |
| log_finals | 1 |

Nearby wins lead this contrast in 21 cases. That does **not** show they are globally overweighted: the contribution study also shows the largest adverse point loss when nearby wins are removed. Selecting only mistakes is inherently outcome-conditioned. A useful general predictor can still favor the wrong firm on individual projects.

## Highest-loss cases for review

The complete case table retains every ranking, while `errors.csv` includes source URLs, probability ranks, the three model-level outcomes and score contrasts. The following are the ten largest recent losses, not a representative random sample.

| Year | Project | Favorite | Actual rank 1 | Favorite probability | Winner probability | Winner rank | Main score advantage |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2024 | Salem High School, City of Salem, MA | SMMA | Perkins & Will Architects, Inc. | 50.5% | 12.6% | 3 | nearby_wins |
| 2026 | Everett - Everett HS | AI3 Architects, LLC | Perkins Eastman | 75.9% | 13.9% | 2 | firm_effect_difference |
| 2024 | Kittredge Elementary School, North Andover, MA | Mount Vernon Group Architects, Inc. | Machado and Silvetti Associates, LLC | 69.5% | 15.5% | 2 | nearby_wins |
| 2022 | Hopkinton Elmwood Elementary School, Hopkinton, MA | Drummey Rosane Anderson, Inc. | Perkins Eastman | 56.2% | 16.0% | 3 | nearby_wins |
| 2022 | Dedham Oakdale Elementary School, Dedham, MA | Dore + Whittier Architects, Inc | Jonathan Levi Architects, LLC | 61.0% | 16.1% | 3 | nearby_wins |
| 2026 | Westford - Robinson ES | Dore + Whittier | LaVallee Brensigner Architects | 57.8% | 17.0% | 3 | firm_effect_difference |
| 2019 | Hadley Elementary School, Swampscott, MA | JCJ Architecture, PC | LaVallee Brensinger Architects | 43.4% | 18.7% | 3 | log_grade_wins |
| 2022 | East Longmeadow High School, East Longmeadow, MA | Lamoureux Pagano Associates / Architects, Inc. | Jones Whitsett Architects, Inc. in association with SMMA | 43.5% | 18.8% | 3 | log_wins |
| 2023 | Fall Brook Elementary School, Leominster, MA | Mount Vernon Group Architects, Inc. | Finegold Alexander Architects | 43.0% | 19.6% | 3 | log_grade_wins |
| 2025 | Northborough - Marguerite E. Peaslee ES | LaVallee Brensinger | Flansburg Architects | 49.5% | 20.9% | 3 | log_finals |

For example, Everett 2026 is a confident favorite error, with a large firm-effect contrast. Salem 2024 places the winner third, with nearby history favoring the wrong firm. Reading 2023 still ranks the actual winner second after the identity correction. These are different failure types; one global penalty change is not established as the solution to all of them.

## What this does and does not support next

The evidence supports retaining the current model as a reference while investigating **selection-specific information that could distinguish the favorite from the runner-up**. The 31 runner-up errors are a useful review cohort; the 15 third-place errors deserve a separate audit for missing history, team identity or source interpretation. Review correct cases as controls so a characteristic shared by all firms is not mistaken for an error mechanism.

Any new input must have been available before selection. A concrete source-review candidate is project–firm fit from contemporaneous project briefs and earlier portfolios—for example, a documented relevant project or required team capability that differs between the two firms. Interview/proposal quality is not observed in the existing tables and is not inferred from who won. Later schematic scope or realized performance cannot be silently treated as preselection information.

This analysis does not establish a new feature that will improve accuracy, does not justify blanket extra shrinkage, and does not run another speculative feature search. It narrows the investigation toward missing case-level evidence and provides traceable cases to examine. The earlier same-district experiment remains a modest, unresolved result rather than newly confirmed evidence here.

## Reproduce

```powershell
python scripts/build_error_audit.py
python -m pytest
```

The script refuses to run if the saved contribution gate requires discussion. Outputs in `data/processed/error_audit/`: all cases, error cases with score contrasts and source URLs, cohort summaries, fixed thresholds, input hashes and replay tolerance. Outcome-aware labels such as the winner’s probability rank are diagnostic outputs and must not be used as prediction inputs.

The same archive informed earlier model choices; these are exploratory historical diagnostics, not an untouched holdout. Ranking correlations and small cohorts limit inference. Both the original and corrected reference files remain unchanged.
