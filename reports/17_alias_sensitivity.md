# Firm-name pooling: controlled sensitivity test

Completed 2026-12-14. **Documented name pooling repairs histories but produces only a small, unresolved recent performance gain.** The longer-window point estimate is slightly worse. This is a data-quality correction, not evidence of a substantial prediction improvement.

## Scope and reconstruction

The experiment uses all eight unambiguous spelling/suffix pairs already recorded in `data/processed/near_duplicate_resolution.csv` with status `resolved`, `in_spelling_pool=1`, and `joint_venture_line=0`. The mapping is not chosen from which missed winners improve. The two joint-team pairs and ambiguous Perkins Eastman/DPC pair remain separate.

The underlying `competitors.csv` and `selection_events.csv` are reread with their original sample flags, outcomes, published ranks and project categories. An identity-mapping rebuild first reproduces all 794 rows and 273 rankings, including earlier wins, appearances, same-grade wins, newcomer flags and three-year win history. The rebuilt reference probabilities then reproduce the frozen evaluation to absolute tolerance 1e-10 on every finalist.

Only after that control passes are the spelling pairs pooled. All decision-date histories are rebuilt through the existing source-table feature builder. Recency-decayed wins and nearby wins are recomputed using the pooled IDs and the same reviewed town points. Firm effects are refitted on pooled identities. Simply changing IDs while retaining the old numeric histories would be inconsistent.

There are **zero within-ranking identity collisions**. No finalist is dropped or combined with a competing alternative, and no outcomes or choice-set sizes are changed. Pooling reduces the modeled firms from **82 to 76**: six pairs have both IDs in the eligible modeling sample; the other two do not reduce this sample’s firm count. All source and frozen-reference files remain unchanged, with rebuilt data stored separately.

| Reviewed spelling/suffix pair | Paired ID A | Paired ID B |
| --- | --- | --- |
| Symmes Maini & McKee Associates, Inc. / Symmes Maini McKee Associates, Inc. | f_e47b019976 | f_e2de53261e |
| Taylor & Burns, Inc. / Taylor & Burns Architects | f_26c0d80ab5 | f_0f81d44a36 |
| LaVallee Brensinger Architects / LaVallee Brensinger | f_b7c042c2cf | f_09a27e457b |
| Lamoureaux, Pagano & Associates, Inc. / Lamoureaux Pagano Associates Architects | f_8de622fc91 | f_4f8f1c626c |
| Caolo & Bieniek Associates, Inc. / Caolo Bieniek Associates, Inc. | f_e2e2819afa | f_e5ca9b4311 |
| CBT/Childs Bertman Tseckares Inc. / CBT/Childs Bertram Tseckares, Inc. | f_643459c5db | f_70690af3e0 |
| William Rawn Associates, Architects, Inc. / William Rawn Associations, Architects, Inc. | f_428da017c5 | f_c50e90c627 |
| Machado and Silvetti Associates, LLC / Machado Silvetti Associates, LLC | f_09c9ae5963 | f_514f30b12e |

## Two corrected-model comparisons

1. **Pooled, frozen settings:** refit coefficients and firm effects using corrected histories while retaining the original half-life, distance scale, feature ridge and firm ridge chosen for each outer year. “Frozen settings” does not mean frozen coefficients.
2. **Pooled, retuned settings:** independently retune the unchanged M2 + location specification on corrected data. The grid remains half-life 2/5/10 years, distance 10/25/50 miles, feature ridge 0.1/0.3/1/3/10/30/100, and firm ridge 1/3/10/30: 252 settings. Inner walk-forward uses the four preceding observed years; each fit uses strictly earlier years.

Both use the same outer years and rankings as the original reference. Feature standardization uses training data only, unseen firms have zero offset, same-day selections do not update one another, and coefficients stay fixed within each test year while strictly earlier selections update history.

## Results

Lower loss and Brier are better. Accuracy uses the same fractional credit for tied leaders as Report 16. Brier is summed over alternatives within a ranking, then averaged over rankings.

| Window | Model | Rankings | Log loss | Brier | Favorite accuracy | Gain vs frozen reference (95% interval) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 2014-2026 | Frozen reference | 174 | 0.9591 | 0.5802 | 50.6% | 0.0000 [0.0000, 0.0000] |
| 2014-2026 | Pooled, frozen settings | 174 | 0.9594 | 0.5806 | 50.6% | -0.0002 [-0.0049, 0.0057] |
| 2014-2026 | Pooled, retuned settings | 174 | 0.9603 | 0.5812 | 50.0% | -0.0012 [-0.0096, 0.0076] |
| 2019-2026 | Frozen reference | 99 | 0.8919 | 0.5429 | 52.5% | 0.0000 [0.0000, 0.0000] |
| 2019-2026 | Pooled, frozen settings | 99 | 0.8890 | 0.5412 | 53.5% | 0.0029 [-0.0042, 0.0126] |
| 2019-2026 | Pooled, retuned settings | 99 | 0.8892 | 0.5414 | 53.5% | 0.0027 [-0.0095, 0.0165] |

On 99 recent rankings, the fully retuned corrected model improves loss by **0.0027**, about **0.3%**, with paired interval **−0.0095 to +0.0165**. Correct favorites rise from **52 to 53**, an accuracy gain of 1.0 point [0.0, 3.0]. Over all 174 outer rankings, corrected retuned loss is slightly worse (0.9603 versus 0.9591), and correct favorites decline from 88 to 87. Neither loss difference is resolved.

The frozen-settings comparison is also nearly unchanged: recent loss 0.8890, full-window loss 0.9594. There is no basis for selecting between the two corrected variants using these tiny outer-test differences.

## Directly changed and other rankings

A ranking is “directly changed” if a finalist’s ID or any modeled history changes under pooling, checked across all tested half-lives and distance scales. This flags 34 outer rankings, including 25 recent ones. Other rankings can still receive different predictions because coefficients and firm effects are refitted using the complete corrected training data.

| Recent cohort | Rankings | Reference loss | Pooled frozen-settings loss | Pooled retuned loss |
| --- | ---: | ---: | ---: | ---: |
| directly_changed | 25 | 0.9562 | 0.9460 | 0.9545 |
| unchanged_predictors_and_id | 74 | 0.8702 | 0.8697 | 0.8671 |

Every subgroup loss-gain interval includes zero. The recent accuracy increase occurs on the Norwood Coakley ranking of 2020-11-17, whose own ID and numeric histories did not change: the refitted scoring function changes a close favorite. That illustrates why the overall effect cannot be inferred from a single corrected firm.

## Reading example

For the 2023-11-21 Reading J. Warren Killam ranking, the LaVallee Brensinger row changes from **zero prior appearances and wins** to **eight prior appearances and one win**. Its predicted probability rises from **23.4% to 33.2%** under both corrected variants. It is still below Finegold Alexander’s 37.2%, so the corrected history does not fix this top-choice error.

This confirms the specific measurement defect while limiting the prediction claim. A real data defect can matter to individual probabilities without producing a measurable aggregate accuracy improvement. Known spelling corrections should be justified by identity evidence, not by whether a loss score improves.

## Limits and reproducibility

Intervals use 2,000 paired ranking-resampled draws, seed 20261020, conditional on fitted predictions. They do not refit tuning or account for repeated-firm, district or temporal dependence. Two corrected-model variants and subgroup slices are exploratory and have no multiplicity adjustment. These windows overlap and the archive has already informed sequential model choices; this is not a fresh holdout.

The correction covers only the documented spelling pool. It does not merge joint ventures with parent firms, settle Perkins Eastman/DPC, repair school-category labels, or establish historical legal succession for any additional names.

```powershell
python scripts/build_alias_sensitivity.py
python -m pytest
```

No new package or external download is needed. Outputs in `data/processed/alias_sensitivity/`: applied pairs, rebuilt model frame, old/new feature audit, finalist probabilities, selected annual settings, per-ranking scores, full/affected/unaffected summaries, and source hashes/settings/versions. Duplicate alternatives or a failure to reproduce the original source histories/probabilities cause an explicit error. The frozen reference, original processed tables, main pipeline and dashboard are preserved.
