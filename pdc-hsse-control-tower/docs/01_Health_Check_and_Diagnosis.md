# 01 · Project Health Check & Diagnosis (Phases 1–2)

**Input:** `PDC_PowerBI_V2_1_Consultant_Performance_REISSUED_2026-12-01.zip`. It was imported verbatim as git commit `154140b` (the baseline). The original zip was not modified.
**Method:** I ran static inspection with Microsoft's published JSON schemas (`developer.microsoft.com/json-schemas/fabric/...`), a TMDL/DAX reference checker, a layout checker and a manual review of the M, DAX and PBIR. Power BI Desktop was **not** available, so nothing here is a runtime result.
**Machine-readable evidence:** `docs/qa/baseline_schema_validation.json`, `docs/qa/baseline_semantic_validation.json`

## Structural verdict on the v2.1 package

| Check | Result |
|---|---|
| `PDC KPI Dashboard.pbip` against `pbipProperties/1.0.0` | **PASS**. Launcher is valid; the artifact path resolves to `PDC_KPI_Dashboard.Report`. |
| `definition.pbir` (`definitionProperties/2.0.0`) `byPath` → `../PDC_KPI_Dashboard.SemanticModel` | **PASS** |
| 117 schema-bearing JSON files (report, pages, 102 visuals, platform, settings) | **117 PASS / 0 FAIL** |
| Report → model bindings (361 field references), DAX references (58 measures), relationships (12), sortBy and variations | **0 broken** |
| Bookmarks | None exist in the project. There is nothing to preserve or repair. |

The schema-validation error reported for an *earlier* package does **not** reproduce on this v2.1 package. No structural blocker prevented feature work.

## Findings

| ID | Severity | Finding | Disposition in v2.2 |
|---|---|---|---|
| H-01 | Blocker (data) | The supplied package contains **only the PBIP**. The Week 39 consultant workbooks, entity master, KPI master and governance log are not included. `cache.abf` is XPress9-compressed and cannot be read without the Analysis Services engine. | Reconciliation of 99/20/12, the W39 audit figures and the 34 mandatory KPIs is **NOT TESTED**. Model Assurance section D was added so these checks run at the first Desktop refresh. |
| H-02 | High | **No drill-through exists anywhere** in the report, but the requirement is to drill from the consultant portfolio to project detail. | **Fixed.** Project & Contractor Performance is now a drill-through target on `DimProject[Contract_No]`, with a Back button. |
| H-03 | High | **Inconsistent saved week selections** across pages: Week2 (hidden), Week7 (Consultant, Project), Week19 (Operation Area), Week38 (Executive) and Week39 (Risk). An executive moving between pages saw different weeks without being told. | **Fixed.** Every visible page is now saved on Week39. |
| H-04 | Medium | `Default_Reporting_Week_Key = 202636` is used whenever no single week is selected. That disagrees with the W39 release. | **Changed to 202639.** Must be confirmed in Desktop (F05). |
| H-05 | High | Project & Contractor Performance had a stored Operation Area preset of **EOA**. A drill-through to any non-EOA project would have shown an empty page. | **Cleared.** The COA preset on Operation Area Performance is **kept**: that slicer is deliberately configured not to filter the area-comparison charts, so it is intentional design. |
| H-06 | Medium | On the Executive Overview, the KPI card row 1 (y = 69, h = 108) overlapped row 2 (y = 155) by 22 px, so the card outlines collided. | **Fixed.** Only the height of the 5 row-1 cards changed (108 → 84). |
| H-07 | High (latent) | `DimProject` was built with `Table.Distinct` over *(Contract_No, Project_Name, Operating_Area)*. If a contract carries two spellings, the key is duplicated and the **refresh fails**. | **Hardened.** The table is now grouped on `Contract_No`, and variants are counted in `Attribute_Variant_Count` rather than merged. Output is identical when the data is consistent. |
| H-08 | High | The model has no consultant dimension. Identity lives only on `FactKPI` text columns, and no consultant company field exists in any source. | **Added `DimConsultant`** (key `Consultant_ID`). Company comes only from an optional governed master and is never inferred. |
| H-09 | High | **v2.1 Consultant page defects.** (a) The identity table listed Consultant × Contract rows dominated by technical IDs. (b) The comparison bar chart **ranked** consultants on raw KPI-weighted achievement, with no portfolio size or coverage shown. (c) The portfolio table was titled "KPI Performance Detail (rated KPIs, worst first)", a copy from the project page. (d) The cards mixed a week-pinned achievement with slicer-dependent rates. With no week selected, *On Target* and *Critical Rate* aggregated **all weeks** while *Achievement* showed the default week. (e) It had no reporting assurance and no drill-through. | **Page rebuilt** (see 02 Change Log). |
| H-10 | Medium | `Green/Amber/Red Assessments` and `Green Rate` filter `RAG_Status = "Green"/"Amber"/"Red"`. The source labels are "On Target"/"At Risk"/"Critical" (see `Baseline RAG Recon`), so these measures most likely return blank. No visual uses them. | **Not changed**: this is an approved measure and I have no authority to redefine it. Flagged in the backlog (B-12). |
| H-11 | Medium | `Average Achievement` is **uncapped**. A higher-is-better KPI far above target (e.g. 300 %) can dominate the averages. | **Not changed** (needs a governance decision). Disclosed in the CPI page footnote and in the backlog (B-05). |
| H-12 | Low | `Achievement Change` is a difference of percentages but is formatted as `%`. | Left unchanged on existing pages. The CPI page uses the new `Achievement Change (pp)` and `Like-for-Like Achievement Change (pp)`. |
| H-13 | Info | `Submission_Status` and `Action_Status_Key` are null in the v1 source. The v2.1 submission and action-lifecycle measures correctly return blank. | Unchanged. Reporting assurance is provided through a new governed register (see 03). |
| H-14 | Info | The data is **DEMO / synthetic**. Evidence: `_DEMO` source file names, the `Demo_Flag` column and the Model Assurance notes. | `[Data Provenance Status]` is shown on the CPI page banner. |
| H-15 | Medium | Source paths are hard-coded to one user profile (`C:\Users\af240\Downloads\...`). | Unchanged; they are parameters. See backlog B-01 (SharePoint / Fabric Lakehouse). |
| H-16 | Low | A hidden scratch page, "Page 1", has 5 overlapping visuals and a Week2 preset. | Untouched (hidden in view mode). Backlog B-14. |
| H-17 | Low | Auto date/time is on, which creates 5 `LocalDateTable_*` tables. | Unchanged. Backlog B-10 (a single governed date dimension). |
| H-18 | Info | The `Projects Requiring Attention` thresholds (Critical ≥ 60 % and achievement < 85 %) are DEMO values, as the measure's own comment says. | Reused, not redefined. Labelled "provisional" everywhere it appears. |
