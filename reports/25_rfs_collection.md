# RFS collection: first broad pass

Collected December 14–15, 2026. This is a document collection and coverage audit, not a model experiment.

## What was obtained

**40 distinct source PDFs across 32 projects:** 27 main designer RFS documents, nine designer addenda and four designer notices. Exact-byte mirrors are deduplicated; all retrieved source aliases and hashes are retained. The 27 main RFS documents cover 27 projects; 26 have a reviewed heading date and one partially completed Nashoba document has an unresolved date. Six main RFS documents carry draft, review or placeholder flags. A filename containing “Final” is not proof of an issued procurement version.

The original PDFs preserve all pages and downloaded bytes. Two separate downloadable bundles are provided with this collection: full original packages (103.9 MiB) and reading copies (20.4 MiB). Main-RFS reading copies omit appendices only where an end-of-RFS marker is found; otherwise the entire source is retained. Addenda and notices are retained in full. The repository stores the extracted reading text, catalog and hashes; bulk PDF packages are supplied separately rather than adding more than 100 MiB to git.

## Coverage and search limits

A broad public-web pass attempted 272 interpretable case labels from the 273-ranking research archive, with an initial priority pass over recent cases and stronger follow-up searches on selected gaps. Search leads are not accepted project matches: the source receipt's query-case hints only describe how a result was discovered. Collection then inspected 104 distinct source URLs, yielding 50 successful PDF downloads, 22 access failures, ten HTML indexes and other excluded/irrelevant documents. Of 42 distinct downloaded PDF hashes, two were non-school facilities and were excluded from the delivered collection.

**RFS documents provisionally link to 24/273 archive cases, including 22/99 recent cases (2019–2026).** A further five cases have only an addendum or notice. The provisional links use reviewed document project names, district names and document dates where available; multiple procurements for the same school are kept distinct by date. For example, the collected Medfield RFS is dated May 13, 2026 and is not attached to the 2019 Dale Street selection. The Nashoba record can be associated by project name but is undated and has placeholders; it is not established as preselection evidence.

Documents for Minuteman, Jabish Brook and Burlington High were also retained despite lacking a reliable link to the current evaluation sample. The archive includes one malformed case label (“October 19” / “Tuesday”), which is flagged for separate review rather than guessed or silently repaired in this collection. Unobtained means not obtained in this search pass, not evidence that no RFS exists. Some public notices point to request-only distribution or procurement portals; old URLs also return errors. No completeness claim is made for either period or addenda sets.

## How to use the collection

- [Catalog](../data/processed/rfs/catalog.csv): reviewed project/heading dates, source URLs and SHA-256 hashes, version flags, original page counts, reading-copy page ranges and provisional selection links.
- [Case coverage](../data/processed/rfs/case_coverage.csv): every evaluation case, including gaps and the malformed-label flag.
- [Source aliases](../data/processed/rfs/source_aliases.csv): duplicate download URLs without double-counting the same bytes.
- [Access log](../data/processed/rfs/access_log.csv): failed, excluded and inspected sources as well as saved documents.
- [Summary](../data/processed/rfs/summary.json): counts and coverage.
- [Reading text](../data/reference/rfs/core): main-document text for inspecting and coding requirements. These are extraction outputs; use the corresponding PDF when layout, checkboxes or scans matter.

**None is automatically model-ready.** Heading dates, original posting dates and issue/version status are separate facts. Before training, verify the relevant issued RFS and modifying addenda, establish availability before selection, code the same fields for all cases, and review provisional joins. Current catalog fields `publication_verified` and `model_ready` remain false rather than overstating validation. The six flagged main documents are Glenbrook, Galvin, Fox Hill, Fort River, Nashoba and the 2026 Dale Street document.

## Reproduction and maintenance

`python scripts/restore_rfs_originals.py` restores cataloged original packages to a cache outside the git checkout and fails on changed source hashes. `python scripts/catalog_rfs.py` regenerates reading copies/text and the coverage audit from those packages and reviewed annotations. PDF reading copies are ignored by git; tracked text and metadata remain reproducible. The original source archive also provides a durable exact-byte copy when a source link later disappears.

`python scripts/collect_rfs.py` resumes public downloads using the discovery seeds and access log. Search discovery receipts are retained in `data/reference/rfs/search_sources.json.gz`, with additional stronger-search receipts alongside them. Discovery seeds, manually reviewed identities/dates and access failures are preserved; do not overwrite historical source vintages. New documents should be appended with their own hashes and versions. The source collector is a targeted downloader, not an exhaustive crawler, and it does not infer that an uncollected RFS is absent.

The next step is issued-version/addenda verification and consistent target-requirement coding. No model feature, reference prediction or historical evaluation result is changed by collecting these files.

## Main-document inventory

| Project | Document date | Version flag | Reading text | Source |
| --- | --- | --- | --- | --- |
| Nashoba: Nashoba Regional High School | Unresolved | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_a9c936c647cb.txt) | [PDF](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/3447/Nrsd/f1ed747f-5c7b-4c02-97b6-3cc3a98e75f8/RFS__Request_for_Services_.pdf?disposition=inline) |
| Minuteman: Minuteman Regional High School | 2013-01-02 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_a646cfd94a98.txt) | [PDF](https://resources.finalsite.net/images/v1635092993/minutemanorg/v8kvutomk0pwcix2qaxw/Minuteman_Designer_RFS_FINAL_12_20_12.pdf) |
| Arlington: Arlington High School | 2017-08-23 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_fcbbccab8962.txt) | [PDF](https://neep.org/sites/default/files/resources/Arlington.pdf) |
| Amesbury: Amesbury Elementary School | 2018-01-03 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_0447f7146f3c.txt) | [PDF](https://www.amesburyma.gov/DocumentCenter/View/601/January-2018-Request-for-Designer-Services-RFS-PDF) |
| Andover: West Elementary School | 2019-06-06 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_66e26becbb90.txt) | [PDF](https://www.andoverps.net/DocumentCenter/View/6298/Designer-RFS_West-Elementary-FINAL-52319) |
| Lawrence: Francis M. Leahy Elementary School | 2019-08-21 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_585182be7f75.txt) | [PDF](https://www.cityoflawrence.com/DocumentCenter/View/18007/Leahy-ES-Designer-RFS) |
| Fall River: Diman Regional Vocational Technical High School | 2019-11-20 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_4ed7eb3dd781.txt) | [PDF](https://resources.finalsite.net/images/v1709028284/dimanregionalorg/agyv8by0zh2sfohj4ire/dimandesignerrfscompletefinal.pdf) |
| Brookline: John R. Pierce School | 2020-10-07 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_8c4853d46bbb.txt) | [PDF](https://www.brooklinema.gov/DocumentCenter/View/22715) |
| Amherst: Fort River Elementary School | 2021-07-15 | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_4a60e053f205.txt) | [PDF](https://www.amherstma.gov/DocumentCenter/View/56772/Amherst-Fort-River-ES-Designer-RFS-Version-1_For-District-Review-6282021) |
| Whitman: Whitman Middle School | 2022-02-23 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_4c72a8a69a6c.txt) | [PDF](https://cdnsm5-ss10.sharpschool.com/UserFiles/Servers/Server_18535382/File/Central%20Administration/District%20Departments/Business%20Services/Bids/Whitman%20MS%20Designer%20RFS_%2802-23-2022%29.pdf) |
| New Bedford: John B. DeValles Elementary School | 2022-06-22 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_f4e82c14289b.txt) | [PDF](https://newbedford-ma.s3.amazonaws.com/wp-content/uploads/sites/25/20220622182553/22300144-DEVALLES-ELEMENTARY-SCHOOL-DESIGNER-SERVICES-RFS-FINAL-MSBA-APPROVED.pdf) |
| Burlington: Fox Hill Elementary School | 2022-11-23 | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_80911dc2b457.txt) | [PDF](https://www.burlington.org/DocumentCenter/View/9158/Burlington-Fox-Hill-ES-Draft-Designer-RFS-FINAL) |
| Belchertown: Jabish Brook Middle School | 2022-12-07 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_8c7543c4a383.txt) | [PDF](https://www.belchertownps.org/wp-content/uploads/old/Jabish%20Brook%20Middle%20School%20-%20Designer%20RFS%2012.07.2022.pdf) |
| Quincy: Squantum Elementary School | 2023-02-15 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_421ed18a47fb.txt) | [PDF](https://cms7files1.revize.com/quincyma2024/Purchasing/Bids/2022%20Bids/SQUANTUM%20DESIGNER%20SERVICES/Final%20Squantum%20School%20Designer%20Services.pdf) |
| Canton: William H. Galvin Middle School | 2023-04-05 | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_cae011aa0b85.txt) | [PDF](https://campussuite-storage.s3.amazonaws.com/prod/1558554/bd663f84-57ae-11e8-92d9-124581a691ce/2578121/dfb495a2-d799-11ed-840a-0e6fb9a31469/file/Canton%20Galvin%20Middle%20School%20Draft%20Designer%20RFS%2004.05.23.pdf) |
| Leominster: Fall Brook Elementary School | 2023-08-09 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_92eefa3d347c.txt) | [PDF](https://fallbrookproject.com/wp-content/uploads/2023/12/23-08-09_LFB-Designer-RFS.pdf) |
| Reading: J. Warren Killam Elementary School | 2023-09-13 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_e7e00fea9580.txt) | [PDF](https://www.readingma.gov/DocumentCenter/View/11636/Killam-Designer-RFS-9132023-FINAL) |
| North Attleborough: North Attleborough High School | 2023-10-25 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_789038dd30d9.txt) | [PDF](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/3091/Naps/3fbc2725-af5e-4813-8094-eca506cefcac/North_Attleborough_HS_-_Designer_RFS_Final_231.pdf?disposition=inline) |
| Longmeadow: Glenbrook Middle School | 2023-11-15 | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_71588edd4f66.txt) | [PDF](https://www.longmeadowma.gov/DocumentCenter/View/8337/Designer-RFS-DRAFT-V1--Longmeadow--Glenbrook-MS---11-15-23) |
| Burlington: Burlington High School | 2023-12-06 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_747a527c940b.txt) | [PDF](https://www.burlington.org/DocumentCenter/View/12866) |
| Dracut: Joseph A. Campbell Elementary School | 2024-04-03 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_53d74cc60bc4.txt) | [PDF](https://www.dracutma.gov/DocumentCenter/View/3299) |
| Somerville: Winter Hill Community Innovation School | 2025-06-18 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_3ee0db134d3c.txt) | [PDF](https://s3.amazonaws.com/somervillema-live/s3fs-public/2025-06/Somerville%2C%20Winter%20Hill%20School%20-%20Designer%20RFS_Final.pdf) |
| Medford: Medford High School | 2025-07-30 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_c9c33742ffa2.txt) | [PDF](https://medfordhsproject.com/wp-content/uploads/2025/08/2025.07.30-Medford-HS-Designer-RFS.pdf) |
| Westford: Colonel John Robinson Elementary School | 2025-12-10 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_48658f5a7807.txt) | [PDF](https://westfordma.gov/DocumentCenter/View/17362/Designer_RFS_Westford-Robinason-final-12-08-25) |
| Worcester: Burncoat Senior High School | 2026-01-28 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_b96200c213ea.txt) | [PDF](https://www.worcesterma.gov/sites/default/files/bids/Request%20for%20Designer%20Services%20-%20Burncoat%20HS.pdf) |
| Medfield: Dale Street Elementary School | 2026-05-13 | Draft/review/placeholder | [Text](../data/reference/rfs/core/rfs_ebd9acbd0f88.txt) | [PDF](https://town.medfield.net/DocumentCenter/View/9608/Medfield-Dale-Street-ES-RFS-Reviewed) |
| Shrewsbury: Shrewsbury High School | 2026-05-27 | Issue/version unverified | [Text](../data/reference/rfs/core/rfs_0e752f6ff460.txt) | [PDF](https://www.shrewsburyma.gov/DocumentCenter/View/20970) |

Validation: both ZIP archives pass CRC checks and contain 40 PDFs each; original source hashes are checked before packaging. All 40 tracked reading-text hashes and dated provisional links pass integrity checks. Full repository suite: **108 passed**. The collection scripts require the optional `research` dependencies for PyMuPDF.

Follow-up: [Report 26](26_rfs_coding_pilot.md) codes eight existing RFSs and audits paired firm-history coverage. Downloads are paused as of December 15, 2026.
