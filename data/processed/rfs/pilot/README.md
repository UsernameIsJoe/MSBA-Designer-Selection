# RFS coding pilot — 2026-12-15

Eight purposively selected existing reading copies; no new downloads and no outcome-based sampling. This is a feasibility audit, not a training table or a representative coverage estimate. All records remain **model_ready=false**. Catalog joins and issue/publication dates remain provisional.

- `coded_evidence.json`: 42 manually reviewed field observations, with reading-text line ranges and SHA-256. Burncoat enrollment numbers require visual PDF evidence (reading-copy pages 2–3), because text extraction omitted the numeric row. The PDF hash is included; its bytes are preserved in the existing reading-copy archive described in Report 25.
- `coverage.csv`: candidate-side availability from the existing dated portfolio audit, joined through the provisional RFS catalog. Presence means at least one observed earlier value; it does not establish a complete portfolio, final issue verification, or comparable cost year/phase.
- [Report 26](../../../../reports/26_rfs_coding_pilot.md): interpretation and next decision.

## Coding rules

| Field | Meaning and handling |
| --- | --- |
| `construction_budget_usd` | Potential construction-cost interval in nominal document-year dollars, not total project cost, final cost, or a midpoint estimate. Preserve conflicting versions. |
| `enrollment_scenarios` | Preserve each named alternative and grade range. `min=null` means only an upper bound is given, not zero enrollment. Never sum current enrollment, optional programs, or district-wide projections into a certified target. Winter Hill's 690 is explicitly labeled current in the RFS. |
| `consolidation` | A study alternative or objective; not evidence the eventual project selected that option. |
| `special_program` | Separate existing context, optional scope and study objectives. A named existing program alone is not an explicit new-facility requirement. |
| `occupancy` | `explicit_requirement` requires direct construction-continuity language. `generic_only` is template discussion of possible swing/occupancy issues. `already_relocated` does not settle future construction logistics. No row means unclassified, not absence. |
| `energy` | Separate study objectives, conditional goals and aspirations. Standard LEED/CHPS text alone is not a distinguishing specialist requirement. No row means unclassified. |
| `site` | Record the specific condition, its scenario and any internal tension; do not turn generic site investigations into an affirmative constraint. |
| `procurement` | Distinguish a listed objective from evaluation of a route; neither proves the final procurement decision. |
| `budget_version_conflict` | Review gate, not a feature. Resolve issued version and addenda before use. |

This is a selective first pass, not an exhaustive negative coding of all eight documents. Frequency counts for optional fields cannot be interpreted as prevalence. Text line ranges establish an evidence location; PDF visual rows establish facts absent from extraction. Source text/PDF hashes prevent silent drift. The integrity audit checks references and derived coverage, not semantic correctness of manual judgments.

Before modeling: verify target identity, issued RFS and applicable addenda, pre-selection availability, earlier firm-project joins and dates, common definitions/units and cost-year treatment. Treat missing firm history as unknown. Keep the current research reference and frozen prospective predictions intact.

Run from repository root: `python scripts/audit_rfs_pilot.py`.
