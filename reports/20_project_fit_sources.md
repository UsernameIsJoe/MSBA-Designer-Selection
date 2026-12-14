# Project–firm fit: source feasibility audit

Reviewed 2026-12-14. This is a source investigation, not a fitted experiment. The corrected M2 + location reference and its predictions are unchanged.

## Decision

**Proceed with a dated source inventory, starting with target design enrollment and prior MSBA project experience.** MSBA provides a credible recurring backbone, but a complete, centrally downloadable historical project–firm-fit dataset has not been established. Detailed briefs and applications are distributed across districts. No performance improvement is claimed.

The strongest distinction is between information MSBA collects and information it publicly distributes in bulk. Standard forms support consistent definitions, but do not establish universal historical public access.

## Sources checked

| Source | Useful information | Systematic collection assessment | Timing / limitation |
| --- | --- | --- | --- |
| [MSBA project information](https://www.massschoolbuildings.org/projects/reporting-for-projects/capital-planning-data-and-information-project-information/) and board Project Overview Reports | MSBA project ID, district, school, phase, program, scope, procurement, designer, OPM and other consultants | Best centralized backbone. Board archive links permit dated snapshots; PDF layouts need extraction and review | Current status is not historical knowledge. Missing fields are acknowledged for some audit/complete projects. Reports are pipeline snapshots, not a complete firm portfolio |
| [December 2019 board report](https://www.massschoolbuildings.org/wp-content/uploads/2019/11/Project-Overview-Report-December-2019-Final-Merged.pdf) | Repeated project-status table with project IDs and consultant roles | Downloaded successfully; extracted 312 unique IDs against 312 declared projects | Internal table date 2019-11-08; board date 2019-12-11. Internal date alone does not establish public availability |
| [June 2023 report](https://www.massschoolbuildings.org/sites/default/files/edit-contentfiles/About_Us/Board_Meetings/2023_Board/6.21.2023/Project_Overview_Report_June2023.pdf) | Same broad status fields; 317 declared projects, table dated 2023-05-24 | Search-readable table inspected; no full extraction/count validation | Agawam is in feasibility with a designer but blank scope: missing scope is real, not a parser zero |
| [October 2026 report](https://www.massschoolbuildings.org/sites/default/files/edit-contentfiles/About_Us/Board_Meetings/2026_Board/10.28.2026/Project_Overview_Report_October_2026_Board.pdf) | Same broad fields; 394 declared projects, table dated 2026-10-02 | Search-readable sample inspected; no full extraction/count validation | Early-stage projects still have scope dashes. Old and migrated download links can fail; resolve through board indexes and record failures |
| [MSBA designer process](https://www.massschoolbuildings.org/core-program-module/module-2-project-team/designer-selection-process/) | Required RFS, annual Master File Brochure, standard project application; selection criteria | Standardized collection process, not evidence of a bulk public submissions archive | Districts file project applications; MSBA receives MFBs. Actual dated versions are needed, not current blank templates |
| District RFS and attachments | Design enrollment/options, existing conditions, educational programs, budget ranges, site constraints | Common structure across the small sample; distributed discovery rather than one API | Verify issued version and addenda. Preserve alternative scenarios and distinguish existing from proposed scale |
| Actual dated designer applications | Relevant prime-firm projects, dates, costs, personnel, consultants; broader than MSBA wins | Reading supplies all four applicant PDFs publicly; general coverage unknown | Self-reported qualifications. Separate prime experience from consultant experience and completed from proposed/ongoing work |
| [MSBA public records](https://www.massschoolbuildings.org/resources/general/public-records-requests/) | SOIs, agreements and designer selection materials are listed record categories | Potential gap-filling route; availability/format must be established | No request submitted. Public records are not automatically downloadable or guaranteed complete |

Source access matters: legacy MSBA PDF URLs sometimes remain search-readable while direct downloads return 404. The 2019 migrated PDF downloaded successfully. Search accessibility is not counted as a successful machine download.

## Small project check

Purposive four-project check, restricted to 2023 selections: two model errors and two correct favorites, classified from `data/processed/error_audit/cases.csv`. This is a feasibility check, not representative coverage measurement. All four are elementary projects; older years and secondary/vocational projects remain untested.

| Project | Model result | Located source | Concrete fields / caution |
| --- | --- | --- | --- |
| Reading, Killam | Error | [Official bid notice](https://www.readingma.gov/bids.aspx?PRINT=YES&bidID=70); [committee RFS draft](https://www.readingma.gov/DocumentCenter/View/11390/2023-08-21-Killam-School-Building-Committee-Packet?bidId=); [four actual submissions](https://www.readingma.gov/872/Request-for-Designer-Services) | Notice gives $62.5–125m construction range and renovation/addition/new alternatives. Draft is not automatically the issued RFS. Do not use the winner's November 30 fee proposal as pre-November 21 evidence |
| Leominster, Fall Brook | Error | [Designer RFS dated August 9, 2023, with SOI attachments](https://fallbrookproject.com/wp-content/uploads/2023/12/23-08-09_LFB-Designer-RFS.pdf) | K–5 design enrollment 610; behavior and ABA programs; prior 1997 study identified. December upload path does not prove preselection publication; verify with procurement record |
| Burlington, Fox Hill | Correct | [RFS dated November 23, 2022](https://www.burlington.org/DocumentCenter/View/9158/Burlington-Fox-Hill-ES-Draft-Designer-RFS-FINAL?bidId=); [December 13 addendum](https://www.burlington.org/DocumentCenter/View/9359) | Separate design options of 325 and 640 pupils. Existing building area is not proposed building area. Filename contains Draft; reconcile against issued procurement and addenda |
| Quincy, Squantum | Correct | [Designer RFS dated February 15, 2023](https://cms7files1.revize.com/quincyma2024/Purchasing/Bids/2022%20Bids/SQUANTUM%20DESIGNER%20SERVICES/Final%20Squantum%20School%20Designer%20Services.pdf) | Current enrollment 363 versus proposed maximum 380, K–5; citywide special-education programs and shelter role. Do not confuse current with design enrollment |

Reading's Finegold Alexander application is a concrete example of usable firm-varying evidence: [actual submission](https://www.readingma.gov/DocumentCenter/View/12056/Finegold-Alexander-23_1009-Killam-Elementary-School-PDF), PDF page 40, describes phased occupied-school renovation. Later sections describe subconsultant experience separately. This confirms extractable content, not comparative superiority or a validated fit score. All finalist submissions must receive the same coding rules.

## What to build first

1. Index board dates and report links. Download with retrieval time, hash and failures; keep internal report date, board date and demonstrated public availability separately. Use a conservative verified availability date before the selection cutoff, never the SOI year as the availability date.
2. Extract historical project ID, designer, program, phase and scope. Deduplicate repeat snapshots by project ID. Review mappings to corrected firm IDs; preserve joint teams and ambiguous names. Match DSP projects through reviewed district/school aliases; do not assume names are unique or infer an ID from a name.
3. Collect target RFS/SOI/design-enrollment documents and addenda. Store document date, issue/version status, source/page, evidence and availability confidence per field. Unknown remains missing, never zero. An existing school's area/enrollment and eventual approved design are distinct quantities.
4. Begin with **enrollment-scale similarity**, if dated prior-project enrollment is recoverable with sufficient coverage. The status list alone does not provide that quantity. Next assess relevant prior scope experience and previous work with the already-selected OPM. OPM collaboration is a separate relationship hypothesis, not a proven fit effect. These histories describe observed MSBA work, not all firm experience.
5. Expand the coverage audit across earlier years and school categories before fitting. Report target coverage and finalist-level coverage separately, plus missingness by year, firm and project type. A firm absent from MSBA history has unknown external experience, not no experience.

Do not begin with a simple new-versus-renovation target flag. Many RFSs request a feasibility study of all options, and the eventual preferred option is chosen after designer selection. Occupied-site constraints may be explicit in some briefs, but generic renovation alternatives do not establish occupied construction requirements.

A proposed provenance schema is `selection_id, msba_project_id, firm_id, field, value, unit, role, source_url, page, document_date, verified_available_date, issue_status, coding_status`. Prior experience needs project stage and date; a prior selection is not evidence of a completed building. MFBs are particularly relevant to workload, but historical versions have not yet been obtained.

## Reproducible probe and next gate

Run `python scripts/probe_project_fit_status.py` (standard library plus system `pdftotext`). It downloads the specific 2019 report, checks PDF content, extracts IDs, and fails if unique IDs do not match the declared count. Outputs: [ID inventory](../data/processed/project_fit/status_2019_project_ids.csv) and [hash/access metadata](../data/processed/project_fit/status_probe.json). This only validates ID extraction for one PDF; it does not validate scope/designer extraction or the full archive.

Next gate: establish a sufficiently broad dated inventory and reproducible joins, then choose one low-dimensional feature based on coverage and meaning before looking at its validation gain. Evaluate on the same covered competitions with a matched baseline, report excluded/missing cases and yearly results, and use the existing nested temporal protocol. Do not infer gain from this audit, tune a similarity score on the reviewed mistakes, or restrict training/evaluation to those mistakes.

## Follow-up clarification

The [selection-process review](21_selection_process_feature_review.md) distinguishes prior firm experience from target-match measures: earlier known renovation/new-build experience and budgets remain valid candidates when the target solution is undecided. It also prioritizes active workload, assigned personnel and review-stage evidence. No new feature has been trained.

## Dated-portfolio follow-up completed

[Report 24](24_prior_project_experience.md) extends collection to four snapshots and tests six scope/scale additions. None is adopted. Historical posting dates are not fully verified, and the tests explicitly assume board date plus 90 days. The first prospective forecast is now frozen separately.
