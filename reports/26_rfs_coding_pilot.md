# 26. Can existing RFSs support project–firm fit?

Reviewed December 15, 2026. **Yes, the documents contain useful project distinctions; the paired firm-experience evidence is the limiting factor.** This pilot does not train a model or measure loss. The corrected M2 + location reference is unchanged. Downloads remain paused.

## Scope and evidence

Manually coded eight already-collected RFSs, chosen to span elementary, K–8, comprehensive/vocational high schools, project scales and study alternatives. Selection did not use winners, predicted probabilities or model errors. This purposive sample cannot estimate overall document coverage or feature prevalence. The [codebook](../data/processed/rfs/pilot/README.md), [42 evidence records](../data/processed/rfs/pilot/coded_evidence.json) and [candidate coverage](../data/processed/rfs/pilot/coverage.csv) preserve source hashes, text lines, qualifications and provisional joins.

| RFS | Potential construction budget | Enrollment stated for alternatives | Distinctive information worth preserving |
| --- | --- | --- | --- |
| Fox Hill | $40–85m | K–5: 325 standalone / 640 consolidated | Pine Glen consolidation alternative; collected file has draft/review flag |
| Fall Brook | $45–94m | K–5: 610 | Existing behavior/ABA programs; wetlands and likely environmental permitting |
| Squantum | $60–80m | K–5: maximum 380 | Peninsula access and existing emergency-shelter role; net-zero feasibility objective |
| Killam | $60–100m | K–5: maximum 455 | District-wide space/Pre-K study; conditional net-zero goal; budget-version discrepancy |
| Diman | $40–240m | 9–12: 1,400 / 1,645 / 1,400–1,645 alternatives | Chapter 74 expansion; workshop ventilation and public/program separation |
| Medford | $200–600m | 9–12: maximum 1,395, with additional program options | Academic/vocational integration, Pre-K/therapeutic options, explicit onsite school continuity and phased construction |
| Winter Hill | $175–215m | 690 labeled current; 925 proposed combined K–8 plus Pre-K | Brown consolidation alternatives; scenario-specific Article 97 issue; students already relocated |
| Burncoat | $400–525m | 9–12: 1,400 / consolidated 7–12: 2,125 | High/middle consolidation; site conditions need contextual interpretation |

These are feasibility-stage ranges and alternatives, not approved final solutions. Do not average alternatives into one capacity or infer that renovation/rebuild was already decided. All eight have usable budget intervals; seven have unambiguous design-enrollment figures, while Winter Hill mixes an explicitly current label with a proposed alternative. Four show multiple enrollment/configuration entries, including that Winter Hill distinction. This is evidence of extractable variation, not predictive value.

## What the coding caught

- **Boilerplate can create false features.** Generic renovation/addition/new-build menus, LEED/CHPS deliverables and examples of possible swing-space issues recur. Medford explicitly assumes classes remain onsite during construction; a generic instruction to identify occupancy issues does not establish the same constraint elsewhere.
- **Program context and future requirements differ.** Fall Brook's existing ABA program is context. Medford's optional Pre-K/therapeutic additions and Diman's Chapter 74 study alternatives concern possible future scope. They must retain separate labels.
- **Versions matter.** Killam's collected RFS says $60–100m. The earlier [source audit](20_project_fit_sources.md) recorded $62.5–125m from another source. Neither should silently replace the other; the issued version and applicable addenda need resolution.
- **Text extraction misses facts.** Burncoat's numeric enrollment row is absent from its TXT. Visual inspection of the already-local reading PDF, pages 2–3, recovered 1,400 and 2,125. No new download was needed.
- **A single binary flag can hide conflicts.** Burncoat's background says no known site impacts, while its goals describe topography, groundwater and ledge. Winter Hill is already closed, so generic assumptions about occupied-school construction would misclassify it.

## Can we pair this with firm experience now?

Using the existing Report 24 dated-portfolio feature audit and provisional catalog selection joins:

| Pilot competition | Finalist rows | Earlier project record | Earlier enrollment / construction-cost value |
| --- | ---: | ---: | ---: |
| Fox Hill | 2 | 2 | 2 |
| Fall Brook | 4 | 3 | 2 |
| Squantum | 2 | 2 | 2 |
| Killam | 3 | 3 | 2 |
| Diman | 2 | 0 | 0 |
| Medford | 3 | 3 | 3 |
| Winter Hill | 3 | 1 | 1 |
| Burncoat | 3 | 3 | 3 |
| **Total** | **22** | **17** | **15** |

Enrollment and construction-cost presence happen to match in this pilot; they are separate fields in the CSV. Only **4/8 competitions** have these scale values for every listed finalist. Counts reflect the modeled published lists, which sometimes have two or four entries, not an assumption of three candidates. A missing earlier record is unknown history, not zero experience. These 22 rows still represent only eight competitions.

Existing MSBA snapshots provide broad scope and scale. They do **not** supply the dated firm-project labels needed to compare consolidation, occupied construction, net-zero, or detailed specialist-program experience. They are also sparse snapshots with an assumed board-date +90-day availability rule. Presence alone does not clear that timing assumption, establish complete histories or make nominal costs from different years comparable. No pilot record is model-ready; even filenames marked final do not verify publication or addenda.

A project-only flag such as “consolidation” cannot distinguish finalists in a within-list softmax: an equal score contribution cancels across the list. Its predictive use needs an interaction with differing earlier firm experience. Adding these RFS labels alone would not implement project–firm fit.

## Decision and next work

**Proceed with structured coding of the remaining already-collected main RFSs before expanding downloads.** Preserve budget intervals, named enrollment alternatives, program context and explicit constraints under this codebook. Prioritize comparable enrollment and construction-cost fit because they have partial firm-side support; keep consolidation, phasing and energy fields as a research inventory until matching historical labels exist. Do not add a generic “complexity” score.

Then verify versions/addenda and pre-selection availability for the cases with useful paired coverage. Any first fit test should be a small, pre-specified exploratory challenger on the same eligible competitions as a refitted reference, with missingness and scenario handling fixed in advance. Report competition counts, coverage by year, paired loss differences and correct favorites; do not treat candidates as independent samples or tune many hypotheses on these eight cases. A larger justified test depends on expanding reliable paired coverage, not merely accumulating RFS PDFs.

The pilot supports continuing this data direction, but **does not yet support a credible claim of improved prediction**. No new penalty, MLP or fit feature is adopted.

## Validation

`python scripts/audit_rfs_pilot.py` checks all 42 evidence references against catalog hashes and line/page bounds, budget/enrollment types, unchanged model-readiness gates, and all eight derived candidate-coverage rows against Report 24. Local report/codebook links are checked separately. No model run is needed for this feasibility audit.
