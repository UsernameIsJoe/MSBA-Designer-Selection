# Budget and location additions to M2

Completed 2026-12-10. M2 + location has the lowest loss among the M2 variants in both windows. The recent-window gain over M2 remains unresolved by the paired interval. Budget adds no resolved improvement beyond location.

## Model and validation

M2 retains all four history covariates: log(1 + earlier wins), log(1 + earlier finalist appearances), log(1 + same-grade wins), and recency-decayed earlier wins. It also retains ridge-pooled firm effects, with zero effect for unseen firms. The additions are the same budget-similarity and nearby-win sums used in [Report 12](12_budget_location.md); data joins, 171/273 budget coverage, 273/273 town-point coverage, timing rules, and retrospective budget limitations are unchanged.

For each outer test year, every variant jointly retunes ridge (0.1, 0.3, 1, 3, 10, 30, 100), firm ridge (1, 3, 10, 30), and decay half-life (2, 5, 10 years). Budget sigma (0.25, 0.5) and distance tau (10, 25, 50 miles) are also tuned when present. The four variants therefore search 84, 168, 252 and 504 settings respectively. Original M2 parameters are not frozen when features are added.

Training uses strictly earlier years, with inner validation on the four preceding observed years. Scaling uses training rows only. Same-day wins never enter history. Each test year keeps fixed coefficients while the history features can update using earlier dates in that year. The rerun M2 baseline reproduces the original experiment on every ranking to absolute tolerance 1e-10.

Intervals use paired resampling of rankings (2,000 draws, seed 20261020), conditional on the fitted predictions. They do not refit tuning, adjust for multiple comparisons, or account for repeated-firm, district, or temporal dependence. The larger model search and the sequential exploration of these features make this exploratory evidence, not independent confirmation.

## Results

Lower loss is better. Positive gain means lower loss than M2 on the identical rankings.

| Window | Coverage | Model | Rankings | Log loss | Gain vs M2 (95% interval) |
| --- | --- | --- | ---: | ---: | --- |
| 2014-2026 | all | M2 | 174 | 0.9850 | 0.0000 [0.0000, 0.0000] |
| 2014-2026 | all | M2_budget | 174 | 0.9759 | 0.0092 [-0.0145, 0.0319] |
| 2014-2026 | all | M2_location | 174 | 0.9591 | 0.0259 [0.0005, 0.0530] |
| 2014-2026 | all | M2_budget_location | 174 | 0.9612 | 0.0239 [-0.0061, 0.0531] |
| 2014-2025 | matched_budget | M2 | 103 | 1.0268 | 0.0000 [0.0000, 0.0000] |
| 2014-2025 | matched_budget | M2_budget | 103 | 1.0013 | 0.0255 [-0.0089, 0.0600] |
| 2014-2025 | matched_budget | M2_location | 103 | 0.9860 | 0.0408 [0.0093, 0.0732] |
| 2014-2025 | matched_budget | M2_budget_location | 103 | 0.9881 | 0.0386 [-0.0045, 0.0811] |
| 2019-2026 | all | M2 | 99 | 0.9305 | 0.0000 [0.0000, 0.0000] |
| 2019-2026 | all | M2_budget | 99 | 0.9163 | 0.0141 [-0.0142, 0.0420] |
| 2019-2026 | all | M2_location | 99 | 0.8919 | 0.0386 [-0.0053, 0.0816] |
| 2019-2026 | all | M2_budget_location | 99 | 0.8968 | 0.0336 [-0.0099, 0.0768] |
| 2019-2025 | matched_budget | M2 | 57 | 0.9549 | 0.0000 [0.0000, 0.0000] |
| 2019-2025 | matched_budget | M2_budget | 57 | 0.9262 | 0.0287 [-0.0196, 0.0711] |
| 2019-2025 | matched_budget | M2_location | 57 | 0.9048 | 0.0501 [-0.0023, 0.1020] |
| 2019-2025 | matched_budget | M2_budget_location | 57 | 0.9111 | 0.0438 [-0.0233, 0.1056] |

On all 99 recent rankings, M2 + location improves loss by 0.0386 (about 4.1%), but its interval is −0.0053 to +0.0816. On the full 174-ranking window, the gain is 0.0259 [0.0005, 0.0530], barely above zero under this bootstrap. The overlapping windows are not independent replications.

Adding budget to M2 + location worsens the point estimate by 0.0020 over 2014–2026 and 0.0049 over 2019–2026; both paired intervals include zero. Budget alone also has unresolved gains against M2. M2 + location (0.8919) is only slightly below the simpler M0 + location (0.8973) on the recent window; that difference has not been established as a reliable advantage.

## Reproduce

```powershell
python scripts/build_m2_budget_location.py
python -m pytest
```

Results are saved in `data/processed/m2_budget_location/`: per-ranking losses, yearly chosen parameters, full/matched-budget summaries, incremental budget contrasts, and metadata with grids, versions, and source-table hashes. The original M0-based results remain separate. The legacy pipeline and dashboard are unchanged.
