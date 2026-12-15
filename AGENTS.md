# Repository working instructions

## Research status and decisions

The two status tables near the top of README.md are the maintained research decision log:
- What we currently use
- What we have tried

Whenever work completes or changes an experiment, benchmark, feature, penalty, model,
validation method, or reference dataset, update the relevant table rows in the same commit
as the code, results and report. Include negative and unresolved results. Link the report
or implementation that supports the decision.

Keep these distinctions explicit:
- Planned work is not a completed experiment.
- A challenger is not an adopted reference component.
- An exploratory point improvement is not established superiority.
- The research reference is not automatically the legacy pipeline/dashboard deployment.
- Comparisons using different identity mappings, samples or validation schemes need their
  own context; do not rank them solely by rounded loss.

When the research reference changes, update its definition, review date, data identity
version, evaluation window and metrics in README.md. Preserve historical reports as dated
records; add status links when a planned follow-up is completed.

For a new experiment, document the hypothesis, feature availability, validation, baselines,
decision and limitations. Use strictly earlier information for prediction inputs. Explicitly
label any retrospective sensitivity. Outcome-aware error diagnostics are not training inputs.

## Documentation checks

For documentation-only changes, check relative links, table rendering/structure, and the
reported facts against their supporting files. Do not launch long model runs merely to
validate prose. Model/code changes still require appropriate numerical and temporal checks.

## Agreed next capacity-proxy test

Continue reports/22_capacity_proxy_test_plan.md: recent wins over the preceding three years
interacting with historical staff-size bands, retaining main effects and comparing against
both the corrected reference and a main-effects-only extension. Office scale and finalist
patterns are intended proxies for hard-to-access capacity/activity. First expand dated
application staffing coverage and resolve office-versus-firm scope. Never substitute current
headcount for historical staffing or claim a fitted result from the four-applicant, one-project pilot.

The requested existing-data sensitivity is completed in reports/23_capacity_proxy_results.md.
It uses current staffing explicitly retrospectively, while activity-only inputs use strictly
earlier results. Do not present that sensitivity as historical staffing validation or rerun it
as if untested. No extension was adopted; the dated-staff primary remains coverage-limited.

## Prior project evidence and prospective forecasts

Report 24 completes the first four-snapshot scope/scale collection and six-extension test.
None was adopted. Do not repeat the source audit as if only the original 2019 ID probe exists.
Keep source-date assumptions explicit; board date plus 90 days is conservative but is not
verified publication timing. Preserve full choice sets, project IDs, field provenance and unknowns.
Future forecasts live in data/prospective. Never overwrite frozen probabilities or backdate
a forecast. Record subsequent sourced outcomes separately in outcomes.csv; do not count
already-known outcomes as prospective predictions. This workflow is not automatically scheduled.

## RFS collection

Report 25 and data/processed/rfs/catalog.csv record the first broad RFS collection. Use
that catalog and case_coverage.csv before repeating discovery. Preserve source hashes,
heading dates, issue/version flags and original page ranges. Search query-case hints are
not accepted joins. None is model-ready until issued versions, addenda and availability
are checked. Full originals/readable PDFs were delivered separately; text is tracked in
data/reference/rfs/core. Restore source bytes with scripts/restore_rfs_originals.py.
