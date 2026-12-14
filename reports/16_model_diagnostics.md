# Frozen model evaluation and diagnosis

Completed 2026-12-14. Reference: **M2 + location**. The existing per-year settings were replayed, not retuned. All five model/baseline losses reproduce the earlier saved walk-forward results per ranking to absolute tolerance 1e-10.

**Diagnosis:** historical probability forecasts improve on simple baselines, with modest top-choice accuracy and substantial uncertainty. The clearest concrete next experiment is repairing previously documented firm-name splits and rebuilding history, rather than choosing an additional feature from the error table. The reference model remains frozen.

## Overall performance

Accuracy uses uniform random tie-breaking in expectation: a tied winner receives 1 / number of tied leaders. This prevents outcome ordering from giving tied forecasts perfect accuracy, while avoiding the legacy unique-favorite metric that gives equal chance zero credit. Equal-chance accuracy below is the expected success rate for random selection from each actual list, not the result of one simulated set of random picks.

Brier score here is the **sum** of squared candidate-probability errors within a ranking, averaged across rankings, with lower better. The older repository helper averages squared errors within each ranking; those numbers use a different normalization and should not be compared directly.

| Window | Model | Rankings | Log loss | Multiclass Brier | Favorite accuracy | Mean favorite confidence |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2014-2026 | equal | 174 | 1.0440 | 0.6432 | 35.7% | 35.7% |
| 2014-2026 | shrunk_rate | 174 | 1.0429 | 0.6310 | 41.4% | 49.1% |
| 2014-2026 | M0 | 174 | 0.9837 | 0.5991 | 51.1% | 44.8% |
| 2014-2026 | M2 | 174 | 0.9850 | 0.5993 | 49.4% | 48.2% |
| 2014-2026 | M2_location | 174 | 0.9591 | 0.5802 | 50.6% | 50.4% |
| 2019-2026 | equal | 99 | 1.0143 | 0.6313 | 36.9% | 36.9% |
| 2019-2026 | shrunk_rate | 99 | 0.9786 | 0.5999 | 42.9% | 51.0% |
| 2019-2026 | M0 | 99 | 0.9470 | 0.5839 | 51.0% | 47.8% |
| 2019-2026 | M2 | 99 | 0.9305 | 0.5719 | 52.5% | 50.2% |
| 2019-2026 | M2_location | 99 | 0.8919 | 0.5429 | 52.5% | 55.0% |

**Recent interpretation:** 52 of 99 favorites are correct (**52.5%**), with a ranking-bootstrap interval of **42.4%–62.6%**. Equal chance expects **36.9%** on these actual list sizes. The paired accuracy gain is **15.7 points [5.6, 25.7]**. This is historical evidence, not an untouched future test.

M2 without location also selects 52 correct recent favorites. Location improves log loss from 0.9305 to 0.8919 and Brier from 0.5719 to 0.5429 without increasing that count: probability quality and winner-picking accuracy are different measures. Equal chance has loss 1.0143 and Brier 0.6313; the model reduces these by about **12%** and **14%**, respectively.

| Recent paired loss comparison | Gain | Ordinary 95% interval |
| --- | ---: | --- |
| M2 + location versus equal | 0.1224 | [0.0388, 0.2032] |
| M2 + location versus shrunk_rate | 0.0867 | [0.0087, 0.1609] |
| M2 + location versus M0 | 0.0551 | [0.0057, 0.1037] |
| M2 + location versus M2 | 0.0386 | [-0.0053, 0.0816] |

Positive gain means lower model loss. These comparisons remain exploratory after sequential model development on this archive.

## Probability calibration

The mean recent favorite forecast is **55.0%**, versus **52.5%** observed wins: a 2.5-point aggregate confidence surplus. That is not enough to establish a general overconfidence problem. Confidence-bin results vary in direction and have wide intervals.

| Recent favorite probability bin | Rankings | Mean forecast | Actual win rate | Rate interval |
| --- | ---: | ---: | ---: | --- |
| 0%–40% | 8 | 38.3% | 37.5% | [13.7%, 69.4%] |
| 40%–50% | 33 | 44.6% | 33.3% | [19.8%, 50.4%] |
| 50%–60% | 26 | 55.3% | 50.0% | [32.1%, 67.9%] |
| 60%–70% | 18 | 64.8% | 66.7% | [43.7%, 83.7%] |
| 70%–80% | 10 | 73.0% | 90.0% | [59.6%, 98.2%] |
| 80%–100% | 4 | 83.6% | 100.0% | [51.0%, 100.0%] |

Favorite-bin intervals use Wilson intervals when outcomes are binary, treating rankings as Bernoulli trials; they do not account for repeated firms or temporal dependence. An important small-sample example: all four recent favorites above 80% won, but their observed-rate interval is roughly **51%–100%**, not 100%–100%. No claim of reliable high-confidence calibration is justified by four examples.

The output also provides pooled candidate-level calibration, with entire rankings resampled to preserve within-list dependence. Nonparametric candidate intervals are suppressed for bins containing only zero or only one outcomes, where bootstrap uncertainty would be falsely degenerate. Empty-bin bootstrap draws are counted. Bins are fixed before evaluation and are descriptive, not calibration-training targets.

**Implication:** these diagnostics do not justify simply increasing every penalty or applying a global probability adjustment. A calibration experiment could still be tested later using only earlier out-of-sample forecasts to learn its adjustment, but fitting an adjustment on all reported test outcomes and rescoring them would be optimistic.

## Year-by-year stability

The model has positive loss-gain point estimates versus equal chance in **8 of 8 recent years**, but 2020 and 2024 are almost neutral. It beats shrunk rate in **6 of 8**. Most yearly intervals cross zero, and the yearly cohorts have only 9–15 rankings. These are not eight independent confirmations.

| Test year | Rankings | Model loss | Equal loss | Gain vs equal | Gain vs shrunk rate | Favorite accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2019 | 15 | 1.044 | 1.099 | 0.054 | 0.193 | 40.0% |
| 2020 | 12 | 0.996 | 0.997 | 0.001 | -0.021 | 25.0% |
| 2021 | 9 | 0.963 | 1.099 | 0.135 | 0.154 | 44.4% |
| 2022 | 12 | 0.840 | 1.031 | 0.191 | 0.098 | 66.7% |
| 2023 | 12 | 0.843 | 0.987 | 0.145 | 0.036 | 58.3% |
| 2024 | 15 | 0.901 | 0.902 | 0.001 | -0.033 | 46.7% |
| 2025 | 13 | 0.771 | 1.005 | 0.234 | 0.134 | 69.2% |
| 2026 | 11 | 0.753 | 1.025 | 0.272 | 0.155 | 72.7% |

Training-versus-test losses are saved per year. Recent test loss is usually lower than the mixed historical training loss, so there is no simple recent pattern of excellent training fit followed by uniformly poor later forecasts. Different year mixes and field sizes prevent reading that gap as a pure measure of overfitting. This check does not identify insufficient optimizer iterations or justify a shorter training window by itself.

## Where performance is weak

| Recent cohort | Rankings | Model loss | Equal loss | Gain | Favorite accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| All firms seen at annual fit | 79 | 0.834 | 0.986 | 0.152 | 57.0% |
| At least one firm unseen at annual fit | 20 | 1.120 | 1.127 | 0.007 | 35.0% |

The point gain is concentrated on familiar-firm lists. The unseen-firm group is only 20 rankings, so the difference is descriptive and is not proof that every newly observed firm is mispriced. Genuine newcomers, joint teams and firms with split name histories are different cases.

Two- and three-firm lists have similar positive recent point gains versus chance. The two four-firm lists do poorly, but two examples cannot justify a new field-size rule. School-type and newcomer breakdowns are saved; groups with fewer than 10 rankings are flagged, and subgroup intervals are unadjusted.

## Costly mistakes and data audit

The full error table records actual winner probability, favorite, confidence, source project label, and losses versus every baseline. The following are the five largest recent losses; they are descriptive review cases, not evidence of unobserved panel motives or automatic grounds to rewrite a source outcome.

| Year | Project | Favorite | Actual rank 1 | Favorite probability | Actual-winner probability |
| --- | --- | --- | --- | ---: | ---: |
| 2026 | Everett - Everett HS | AI3 Architects, LLC | Perkins Eastman | 70.7% | 14.6% |
| 2024 | Salem High School, City of Salem, MA | SMMA | Perkins & Will Architects, Inc. | 45.3% | 15.6% |
| 2022 | Hopkinton Elmwood Elementary School, Hopkinton, MA | Drummey Rosane Anderson, Inc. | Perkins Eastman | 56.5% | 16.0% |
| 2026 | Westford - Robinson ES | Dore + Whittier | LaVallee Brensigner Architects | 56.4% | 16.1% |
| 2022 | Dedham Oakdale Elementary School, Dedham, MA | Dore + Whittier Architects, Inc | Jonathan Levi Architects, LLC | 61.1% | 16.2% |

The existing [Report 07](07_local_contrasts.md) already documents eight unambiguous spelling/suffix pairs that remain separate IDs, two joint-team pairs excluded from simple pooling, and an ambiguous Perkins Eastman/DPC pair. This audit uses only that pre-existing spelling pool; it does not create a mapping by searching for aliases that make missed winners look better.

Among recent predictions, **25 of 99 rankings** include a finalist with additional earlier modeled appearances under a pooled sibling ID. Twelve affected rows are eventual winners, but that does not mean twelve predictions would be fixed. Many are already correctly favored, and some extra histories add only appearances rather than wins.

A concrete case is **LaVallee Brensinger on 2023-11-21**: the stored row has zero prior wins and zero prior finalist appearances, while its documented “LaVallee Brensinger Architects” sibling has **eight earlier modeled appearances and one rank-1 result**. The frozen model assigns the eventual winner **23.4%**. The split also means later appearances cannot share all of the pooled history. A penalty or more optimizer iterations cannot restore records assigned to another ID.

No IDs or outcomes are modified here. The audit counts only additional strictly earlier appearances in the 273-ranking model sample; it is not a rebuilt full-archive history. The gap to a future win never enters a feature.

## Selected follow-up experiment

**Test high-confidence firm-name pooling before adding another model feature.**

1. Start with all eight pre-existing unambiguous spelling/suffix pairs, using the same fixed mapping for every year. Keep joint ventures and the ambiguous Perkins Eastman/DPC pair separate pending evidence.
2. Rebuild every affected history from the underlying source event tables, including counts, same-grade wins, recency decay, location history and firm effects. Renaming IDs while keeping old numeric histories would be inconsistent. Check that canonicalization never creates duplicate alternatives inside a ranking; flag collisions instead of silently changing choice sets.
3. Preserve exactly the original ranking outcomes and evaluation windows. Retune the unchanged M2 + location specification with the same nested walk-forward grid. Save corrected data as a separate sensitivity experiment and preserve this frozen reference.
4. Compare paired log loss, accuracy, Brier and affected/unaffected cases. Decide from the whole sample, not just the Reading example. Record that this remains an exploratory historical test, not a new untouched holdout.

The follow-up is now complete in [Report 17](17_alias_sensitivity.md). It repairs the documented histories but produces only a small, unresolved recent gain. Corrected data and model outputs are stored separately; the reference evaluated here remains unchanged.

## Reproduce and limits

```powershell
python scripts/build_model_diagnostics.py
python -m pytest
```

The replay fits each stored annual model on strictly earlier years using its already chosen settings; it does not retune, change penalty strengths or add features. Original and reconstructed per-ranking losses must match to 1e-10. Within-list probabilities must be finite, nonnegative and sum to one; every list must have exactly one winner.

Outputs in `data/processed/model_diagnostics/`: per-finalist predictions for all five models; summary metrics and paired intervals; favorite/candidate calibration; year/type/field-size/experience breakdowns; per-ranking and error tables; training/test comparisons; standardized feature coefficients by year; spelling-history exposure audit; input hashes and method definitions.

Except for the named calibration intervals, uncertainty uses 2,000 ranking-resampled draws with seed 20261020, conditional on fitted predictions. It does not refit tuning or account for repeated-firm, district or temporal dependence. All subgroup searches and earlier model selection have used this same archive, and the two windows overlap. These are historical diagnostic results; genuine future, recorded-before-outcome forecasts remain the strongest validation.
