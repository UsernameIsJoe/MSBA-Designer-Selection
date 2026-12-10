# Budget size and nearby-win tests

Completed 2026-12-10. The location feature improves the M0 point estimate in both test windows, with positive paired ranking-bootstrap intervals. Budget similarity alone does not show a resolved gain, and adding it to location is also unresolved. These are exploratory results from one archive.

The same additions have also been tested on the full M2: see [Report 13](13_m2_budget_location.md).

## Sources and coverage

- Five official MSBA schematic cost PDFs are saved in `data/raw/costs/`: current elementary (81 projects), middle (32), middle/high (7), high (51), and historical (98). Total: **269 project budgets**. The 98 historical budgets sum exactly to the historical PDF summary, **$4,788,737,077**. Current sheets state June 2026 information; the elementary sheet prints a publication date of August 7, 2026.
- [MSBA source page](https://www.massschoolbuildings.org/projects/reporting-for-projects/capital-planning-data-and-information-cost-data/). URLs, retrieval date, byte counts and SHA-256 hashes are pinned in `data/manifests/budget_location_sources.json`.
- [2025 Massachusetts Census county-subdivision Gazetteer](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_gaz_cousubs_25.txt) supplies municipal internal points. These approximate town location; they are not school-site coordinates or geometric centroids.
- **273/273 rankings located**. A separate reviewed mapping repairs missing or reversed district/school fields and spelling errors without rewriting the original model frame. Regional districts use one town proxy; the school label controls that proxy where available.
- **171/273 rankings matched to a budget (62.6%)**: 157 reviewed name matches and 14 reviewed abbreviations. The remaining 102 are absent from the candidate set or unresolved; no budget is filled in. Joins use district/town plus school names, with an approval or construction month within five years after selection. Candidate scores never become joins automatically. Full decisions are in `data/reference/selection_budget_matches.csv`.
- **110 rank-1 projects qualify for budget history**: confirmed target join, published board month, and the cost-sheet designer resolves to the same firm as rank 1. The historical PDF omits board dates: 49 matched historical target budgets can supply target size but cannot enter dated budget history. Fifteen matched projects have different or unresolved designer IDs; three of those also lack board dates. Joint ventures remain separate.
- The outer test has 174 rankings (2014–2026), of which 103 have budgets. The recent window has 99 rankings (2019–2026), of which 57 have budgets. The matched subset ends in 2025: the source has no matched 2026 targets. Coverage by year and designer conflicts are saved with the outputs.

## Feature definitions and timing

**M0**: standardized log(1 + earlier rank-1 count), with a tuned ridge penalty.

**Budget**: M0 plus the sum of Gaussian similarities in log total-project-budget space over that firm’s earlier qualifying rank-1 projects. Sigma is 0.25 or 0.5. Target size is the eventual schematic total project budget, as requested. A prior project counts only after both its published rank-1 date and board-approval month. Because the date has only month precision, availability is conservatively the last day of that month, strictly before selection. A missing target budget produces zero similarity for all finalists; the baseline history remains usable.

**Location**: M0 plus the sum of exp(−distance / tau) over the firm’s earlier rank-1 projects, using great-circle miles between municipal internal points. Tau is 10, 25 or 50 miles. Same-day and future rankings never enter history. No headquarters or current firm offices enter the model.

**Both**: M0 plus budget similarity and nearby-win history, tuning their two scales together.

The budget analysis is **retrospective**, not a selection-time forecast. Target budgets were approved later. Earlier budgets are also taken from a current compilation that warns values may have changed, so earlier board approval alone does not prove the exact number was available then. The date filter prevents future approvals entering history; it does not reconstruct historical budget vintages. Budget similarity is project-size resemblance, not performance, efficiency, or design quality. Nominal dollars are not inflation-adjusted.

## Validation

Nested walk-forward matches the M0–M2 protocol: fit before each outer year (2014–2026); choose settings using only the four preceding observed years, each fit on its own earlier data. Ridge grid: 0.1, 0.3, 1, 3, 10, 30, 100. Standardization uses training rows only. History may update with earlier selections within the test year, while coefficients remain fixed for that year. Inner-fold computations are cached without crossing their date boundaries.

All models train and tune on the same full history. The matched-budget rows below are a subset evaluation of those predictions, not a separate tuning exercise. Gains are paired per-ranking M0 loss minus model loss; positive is better. Intervals use 2,000 ranking-resampled draws with seed 20261020, conditional on the predictions. They do not refit tuning or account for temporal, district, or repeated-firm dependence. Several feature comparisons are reported without multiplicity adjustment, so a positive interval is promising evidence, not independent confirmation.

## Results

| Test window | Coverage | Model | Rankings | Log loss | Gain vs M0 (95% interval) |
| --- | --- | --- | ---: | ---: | --- |
| 2014-2026 | all | M0 | 174 | 0.984 | 0.000 [0.000, 0.000] |
| 2014-2026 | all | budget | 174 | 0.982 | 0.001 [-0.031, 0.031] |
| 2014-2026 | all | location | 174 | 0.953 | 0.030 [0.004, 0.059] |
| 2014-2026 | all | budget_location | 174 | 0.956 | 0.028 [-0.006, 0.060] |
| 2014-2025 | matched_budget | M0 | 103 | 1.010 | 0.000 [0.000, 0.000] |
| 2014-2025 | matched_budget | budget | 103 | 0.989 | 0.021 [-0.028, 0.067] |
| 2014-2025 | matched_budget | location | 103 | 0.965 | 0.045 [0.011, 0.079] |
| 2014-2025 | matched_budget | budget_location | 103 | 0.962 | 0.048 [0.000, 0.096] |
| 2019-2026 | all | M0 | 99 | 0.947 | 0.000 [0.000, 0.000] |
| 2019-2026 | all | budget | 99 | 0.932 | 0.015 [-0.026, 0.054] |
| 2019-2026 | all | location | 99 | 0.897 | 0.050 [0.004, 0.095] |
| 2019-2026 | all | budget_location | 99 | 0.895 | 0.052 [0.003, 0.100] |
| 2019-2025 | matched_budget | M0 | 57 | 0.972 | 0.000 [0.000, 0.000] |
| 2019-2025 | matched_budget | budget | 57 | 0.932 | 0.040 [-0.030, 0.102] |
| 2019-2025 | matched_budget | location | 57 | 0.903 | 0.069 [0.017, 0.122] |
| 2019-2025 | matched_budget | budget_location | 57 | 0.895 | 0.077 [0.007, 0.141] |

Adding budget to location changes loss by −0.003 over 2014–2026 (gain interval −0.030 to +0.023), and improves it by +0.002 over 2019–2026 (−0.031 to +0.035). Neither resolves an additional budget contribution. Nearby history earns further consideration; this experiment does not establish whether that signal is local familiarity, repeated district work, regional specialization, or another firm characteristic.

## Reproduce and audit

```powershell
python -m pip install -e ".[dev,research]"
python scripts/fetch_budget_location_sources.py
python scripts/parse_schematic_budgets.py
python scripts/build_budget_location.py
python -m pytest
```

The fetch command verifies already-saved files and downloads only missing or changed local copies; it refuses changed upstream bytes. PDF extraction uses drawn column bounds to recover merged budget cells, skips summary columns, and retains source page and column for every project. Representative current and merged historical columns were checked visually. `budget_parse_audit.csv` records every page count.

The reviewed location, budget-match and cost-designer alias tables under `data/reference/` are fixed inputs. `scripts/build_budget_match_candidates.py` only rebuilds suggestions; it does not overwrite reviewed joins. Standard name resolution plus the cost-specific alias table corrects explicit typos and abbreviations without changing the legacy sample.

Outputs under `data/processed/budget_location/`: feature audit, per-ranking losses, yearly chosen settings, summary, coverage by year, designer conflicts, incremental budget comparison, and run metadata with input hashes and library versions. The main pipeline and dashboard still use their existing model definitions.

## Mapping evidence

The original DSP labels supply towns for the reversed and missing-field repairs. Regional mapping is an explicit approximation, stored for review in `selection_locations.csv`. Examples of checked external sources:

- [Tahanto: Boylston](https://profiles.doe.mass.edu/general/general.aspx?leftNavId=100&orgcode=06200505&orgtypecode=6&topNavID=1).
- [South Shore: Hanover](https://profiles.doe.mass.edu/general/general.aspx?leftNavId=100&orgcode=08730605&orgtypecode=6&topNavID=1).
- [Old Colony: Rochester](https://oldcolony.us/about-the-school/contact-us/).
- [Norfolk County Agricultural: Walpole](https://profiles.doe.mass.edu/general/general.aspx?leftNavId=100&orgcode=09150000&orgtypecode=5&topNavID=1).
- [Bay Path: Charlton](https://profiles.doe.mass.edu/general/general.aspx?leftNavId=100&orgcode=08760605&orgtypecode=5&topNavID=1).
- [Franklin County Technical: Montague](https://www.massschoolbuildings.org/news_events/Board_04.29.26/FranklinCounty).
- [Tri-County: Franklin](https://profiles.doe.mass.edu/general/general.aspx?leftNavId=100&orgcode=08780605&orgtypecode=6&topNavID=1).
- [Cutler: South Hamilton](https://profiles.doe.mass.edu/general/general.aspx?dropDownOrgCode=1&leftNavId=100&orgcode=06750010&orgtypecode=5&topNavID=1).
- [Monument Mountain: Great Barrington](https://www.mmrhs.bhrsd.org/internship-program-home).
- [Wyman/Hurld consolidation](https://www.massschoolbuildings.org/index.php/news_events/Board_3.25.15/Woburn_Wyman-ES).
- [Nock/Molin combined renovation](https://www.mds-bos.com/newburyport-nockmolin-school-renovation).
