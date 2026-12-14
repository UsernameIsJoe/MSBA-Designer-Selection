# Started: recent wins × office scale

Agreed 2026-12-14. This is the next capacity-proxy hypothesis. Preserve it across future work: office scale and finalist patterns were proposed as accessible proxies for otherwise hard-to-observe resources and activity. Failure of a particular finalist-pattern encoding does not establish that these concepts have no predictive value.

## Hypothesis and comparison fixed before fitting

Does recent selection activity have a different association with winning for firms of different scale? Retain corrected M2 + location as reference. First define recent wins as log(1 + rank-1 outcomes in the strictly preceding three years), excluding the current selection and all same-day results. This represents incoming commitments imperfectly, not directly measured active workload.

Compare three nested specifications on exactly the same eligible choice sets: reference; reference plus recent wins and staff-band main effects; that model plus recent-wins-by-band interactions. Use 11–50, 51–200 and 201+ bands with 11–50 as reference, only if coverage supports them. Do not estimate empty or effectively unsupported band interactions. Staff bands are categories, not numeric headcounts or midpoint estimates. Regularize added coefficients using the existing nested temporal protocol, with no assumed sign and no arbitrary negative capacity penalty. Report both extension-versus-reference and interaction-versus-main-effects comparisons.

The main-effects control is necessary: an improvement after adding size and interaction together does not establish that the interaction contributed. The model already has related win-history inputs, so inspect redundancy and instability. Preserve full finalist sets; do not drop unknown firms and renormalize the remaining candidates into an easier task. Primary complete-list analysis must report excluded competitions and matched-baseline performance; do not code unknown staff as small. No MLP is needed for this first interaction test.

## First collection batch completed

[Staff observations](../data/reference/capacity_proxy/staff_observations.csv) contain four manually reviewed application-section-4 totals from the [Reading public submission archive](https://www.readingma.gov/872/Request-for-Designer-Services):

| Firm | Reported personnel | Band | PDF page (1-based) |
| --- | --- | --- | --- |
| Finegold Alexander | 42 | 11–50 | 14 |
| LaVallee Brensinger | 65 | 51–200 | 12 |
| Raymond Design Associates | 16 | 11–50 | 14 |
| Studio G | 21 | 11–50 | 17 |

All four covers are dated October 11, 2023. The form asks for the preceding six-month average of prime-firm personnel, with Massachusetts registrations separately identified. Downloads succeeded for all four PDFs, including two that were not readable through web retrieval. The CSV records original URLs, PDF hashes, pages, definition and limitations. Counts were checked in local `pdftotext -layout` output; no generic company-directory estimate was substituted. Application staffing is self-reported rather than independently audited.

This is application-reported prime personnel, not established available school-design capacity. LaVallee lists Boston as primary and Manchester as another participating office; allocating its total between offices is unresolved. Store that ambiguity rather than calling all 65 Boston staff. Do not mix local-office counts and whole-company totals silently. Project-specific firm-ID joins and date-of-availability checks remain pending. The current public posting date alone does not prove the historical public posting date; the dated application establishes the staffing claim submitted for that procurement, subject to issue verification.

The existing `firm_company.csv` staff entries are all marked `2026/latest available` and are not suitable historical inputs. Report 02's historical comparisons using current profiles are descriptive sensitivities, not this predictive test. A dated news item or firm publication may provide a cross-check, but broad employee directories and revenue rankings are not interchangeable with this six-month personnel definition.

## Next collection and fitting gate

Expand application discovery across firms, years, and correct/error cases without selecting staffing sources based on whether they favor the observed winner. Prefer the target's own submission; otherwise use only strictly prior dated observations, with a predeclared maximum age (initial plan: 12 months). Do not backfill from future observations or interpolate using later staffing. Check six- versus twelve-month age sensitivity only after preserving the primary specification. Record mergers, scope and joint ventures explicitly.

Produce coverage by year and band, complete-list counts, within-list band contrasts and training-fold support before fitting. One project provides a source feasibility result, not meaningful validation. If temporal folds lack enough complete choice sets or staff-band variation, report that the test remains blocked by coverage rather than manufacturing a loss estimate. Do not silently switch to current staffing to obtain a result.

After coverage passes, run nested walk-forward comparisons, reporting log loss, favorite accuracy, yearly changes and paired uncertainty. Keep the same 2014–2026 and 2019–2026 windows where supported, explicitly reporting any reduced window. The archive has already been used repeatedly for development, so results remain exploratory. No extension has been fitted and no new component adopted as of this report.

## Completed sensitivity follow-up

At the user's request to test the proposed parameters, [Report 23](23_capacity_proxy_results.md) evaluates recent wins/finals and staff-scale interactions. Activity-only inputs are dated; staff-dependent tests explicitly use existing current profiles retrospectively, without relabeling them historical staffing. None improves recent point loss. The primary historical-staff test above remains pending coverage and no new feature is adopted.
