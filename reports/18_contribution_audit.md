# Contribution study on corrected firm identities

Completed 2026-12-14. **No simpler alternative demonstrates a clear adjusted loss advantage over the corrected full model.** The predeclared gate therefore proceeds directly to [error analysis, Report 19](19_error_audit.md), as requested. This does not prove the existing complexity is optimal; the sample may not resolve modest differences.

## What was tested

The reference is the corrected, independently retuned M2 + location from [Report 17](17_alias_sensitivity.md), with recent loss 0.8892 and 53/99 correct favorites. All variants use the same corrected identities, histories, alternatives, outcomes and evaluation years.

- **Simple:** log(1 + prior wins) and nearby wins: two numeric coefficients, no firm offsets.
- **No firm effects:** all five history/location terms, without firm offsets.
- **Five individual removals:** drop each numeric feature from the full specification in turn, retaining firm effects.

Each variant refits weights and retunes its remaining settings inside the same nested walk-forward: feature ridge 0.1/0.3/1/3/10/30/100; firm ridge 1/3/10/30 where firm effects remain; half-life 2/5/10 years when decay remains; distance 10/25/50 miles when proximity remains. Removed-feature scales are not searched. There are 21 settings for the simple model, 63 without firm effects, 84 when decay or proximity is removed, and 252 for each other removal.

Outer testing covers 2014–2026, training on earlier years. Each outer year uses four preceding observed years for inner validation, each trained only on its own earlier data. Standardization is training-only. Coefficients remain fixed within a test year while strictly earlier events update history. No new information or model family is introduced.

This is a **retuned ablation**, not a comparison of coefficient sizes. It measures what the remaining model can recover after a removal. Correlated history features can substitute for each other; a small removal effect does not mean the feature contains no information, and it is not a causal effect.

## Predeclared gate

Pause for discussion only if a simpler variant has a **positive simultaneous 95% lower bound on recent loss improvement**, and a nonnegative loss improvement over the full 2014–2026 window. Otherwise continue directly to errors. This rule was coded before the completed test results were read.

Ordinary intervals use 2,000 paired ranking-bootstrap draws, seed 20261020. Simultaneous bands use the maximum absolute centered bootstrap error over the seven alternatives in each window. They address this family of comparisons only, not the entire earlier sequence of model development. Repeated-firm and temporal dependence and uncertainty from refitting tuning are not captured.

## Results

Positive gain means a simpler variant has lower loss than the full reference. Accuracy uses fractional tie credit, consistent with Reports 16–17.

| Window | Variant | Log loss | Favorite accuracy | Gain vs full (ordinary 95% interval) | Simultaneous band |
| --- | --- | ---: | ---: | --- | --- |
| 2014-2026 | Full corrected M2 + location | 0.9603 | 50.0% | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
| 2014-2026 | Wins + location only | 0.9505 | 50.2% | 0.0098 [-0.0154, 0.0355] | [-0.0204, 0.0401] |
| 2014-2026 | Full history + location, no firm effects | 0.9610 | 46.6% | -0.0006 [-0.0184, 0.0174] | [-0.0309, 0.0296] |
| 2014-2026 | Remove log prior wins | 0.9549 | 50.6% | 0.0054 [-0.0047, 0.0155] | [-0.0248, 0.0357] |
| 2014-2026 | Remove log finalist count | 0.9595 | 49.4% | 0.0009 [-0.0061, 0.0083] | [-0.0294, 0.0311] |
| 2014-2026 | Remove log same-grade wins | 0.9598 | 48.9% | 0.0006 [-0.0148, 0.0165] | [-0.0297, 0.0308] |
| 2014-2026 | Remove decayed wins | 0.9572 | 51.1% | 0.0031 [-0.0086, 0.0151] | [-0.0272, 0.0334] |
| 2014-2026 | Remove nearby wins | 0.9860 | 46.6% | -0.0256 [-0.0537, 0.0010] | [-0.0559, 0.0046] |
| 2019-2026 | Full corrected M2 + location | 0.8892 | 53.5% | 0.0000 [0.0000, 0.0000] | [0.0000, 0.0000] |
| 2019-2026 | Wins + location only | 0.8942 | 47.5% | -0.0050 [-0.0327, 0.0211] | [-0.0493, 0.0392] |
| 2019-2026 | Full history + location, no firm effects | 0.8904 | 49.5% | -0.0013 [-0.0247, 0.0222] | [-0.0455, 0.0430] |
| 2019-2026 | Remove log prior wins | 0.8837 | 53.5% | 0.0054 [-0.0106, 0.0208] | [-0.0388, 0.0497] |
| 2019-2026 | Remove log finalist count | 0.8870 | 54.5% | 0.0022 [-0.0084, 0.0137] | [-0.0420, 0.0464] |
| 2019-2026 | Remove log same-grade wins | 0.8957 | 50.5% | -0.0066 [-0.0263, 0.0133] | [-0.0508, 0.0377] |
| 2019-2026 | Remove decayed wins | 0.8896 | 53.5% | -0.0004 [-0.0186, 0.0170] | [-0.0447, 0.0438] |
| 2019-2026 | Remove nearby wins | 0.9277 | 51.5% | -0.0385 [-0.0816, 0.0061] | [-0.0828, 0.0057] |

## Interpretation

- The three main recent losses are close: simple 0.8942, no-firm-effects 0.8904, full 0.8892. But correct favorites differ: **47, 49 and 53 out of 99**. Similar probability losses do not guarantee the same favorite rankings.
- Removing nearby wins has the largest adverse point effect: recent loss rises to **0.9277** and full-window loss to 0.9860. Its paired interval still includes zero; this is not an independently confirmed significance claim.
- Removing prior wins slightly improves point loss while leaving recent accuracy unchanged at 53/99. The remaining win-related features can carry overlapping information. Removing the finalist count produces one extra correct favorite, but the loss gain is unresolved.
- No removal has a positive adjusted gain lower bound. The gate returns **proceed_to_error_analysis=true**, without changing or selecting a new reference model.

## Reproduce

```powershell
python scripts/build_contribution_audit.py
python scripts/build_error_audit.py
python -m pytest
```

Outputs in `data/processed/contribution_audit/`: per-finalist probabilities for all variants, selected settings, per-ranking metrics, ordinary/simultaneous summaries, the explicit decision gate and input hashes. Original and corrected reference outputs remain intact. All findings are exploratory on the existing archive; no future holdout was added.
