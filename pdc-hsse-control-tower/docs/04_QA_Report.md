# 04 · QA Report — CPI v2.2

> **Scope: STATIC validation only.** Power BI Desktop / Analysis Services was not available in the build environment. Nothing below is a Desktop rendering, refresh or DAX-evaluation result. Static PASS means the files are structurally and referentially valid; it does **not** prove runtime behaviour.

**Summary:** 22 PASS · 0 FAIL · 17 NOT TESTED  (generated 2026-12-01T11:04:42Z; V2.3 Executive Experience Upgrade - R04 = frozen-page protection check)

Machine-readable: `docs/qa/validation_report.json` (matrix), `release_schema_validation.json`, `release_semantic_validation.json`, `regression_check.json`, `layout_check.json`, `format_property_check.txt`, plus the `baseline_*` equivalents for v2.1. Re-run everything with `tools/qa/run_all.sh <baseline_folder>`.

## Test matrix

| ID | Category | Test | Method | Status | Evidence |
|---|---|---|---|---|---|
| S01 | Structural | PBIP launcher validates against its declared Microsoft schema | static | **PASS** | PDC KPI Dashboard.pbip -> https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json : PASS |
| S02 | Structural | Artifact paths resolve (pbip -> Report; definition.pbir byPath -> SemanticModel) | static | **PASS** | report='PDC_KPI_Dashboard.Report', datasetReference.byPath -> 'PDC_KPI_Dashboard.SemanticModel' (definition.pbism present: True) |
| S03 | Structural | Every PBIR / platform JSON validates against its declared Microsoft JSON schema | static | **PASS** | 287 PASS, 0 FAIL, 12 WARN (no $schema: BUILD_QA.json, diagramLayout.json). Baseline: 117 PASS / 0 FAIL. |
| S04 | Structural | Page order <-> page folders <-> page names consistent; visual folder names match visual names | static | **PASS** | semantic_check: 0 report-structure issues |
| S05 | Structural | model.tmdl table refs <-> table files; sortByColumn and date-variation relationships resolve | static | **PASS** | 21 tables, 0 model/column issues |
| S06 | Structural | No visual outside page bounds; no unintended overlaps on visible pages | static | **PASS** | out-of-bounds=0, unexpected overlaps on visible pages=0 (v2.1 Executive Overview card-row overlap repaired); header-band overlaps by design=20; hidden scratch 'Page 1' retains 0 pre-existing overlaps (untouched, see backlog) |
| S07 | Structural | New formatting properties confirmed by baseline usage, base theme or PBIR schema | static | **PASS** | All new properties reuse v2.1 patterns except the Back button: visualLink.show/type are defined by the PBIR visualConfiguration schema (validated); title.show is a common property; icon.shapeType is runtime-unverified (see F11). |
| S08 | Structural | Portable sources: no developer-machine path; every file-system query resolves through parameter pDataRoot | static | **PASS** | blocking absolute paths=0; pDataRoot parameter=True (default C:\PDC_HSSE\Data); unrooted source queries=none |
| M01 | Semantic | Every table / column / measure referenced by report visuals, filters and sorts exists | static | **PASS** | 495 field references checked, 0 unresolved |
| M02 | Semantic | Every DAX reference ([Measure], Table[Column]) resolves | static | **PASS** | 176 measures + calculated columns/tables scanned, 0 unresolved (table-constructor [Value] allowed) |
| M03 | Semantic | Relationship endpoints exist | static | **PASS** | 16 relationships, 0 broken |
| M04 | Semantic | No bidirectional / ambiguous relationships introduced | static | **PASS** | All 16 relationships single-direction many-to-one; consultant filtering uses DimConsultant -> FactKPI[Consultant_ID] |
| M05 | Semantic | Lexical integrity of all DAX and M blocks (balanced brackets / quotes) | static | **PASS** | semantic_check lexical pass: 0 issues. NOTE: not a full DAX/M parse - no TOM/Analysis Services engine available. |
| M06 | Semantic | Dimension keys unique by construction (DimProject, DimConsultant) | static | **PASS** | Power Query Table.Group on the key + blank-key exclusion; variants counted, not merged. Runtime uniqueness: see F09. |
| M07 | Semantic | Week-pinned measures share one filter pattern; rates use distinct numerators/denominators | static review | **PASS** | All 'Week *' measures wrap existing governed measures in REMOVEFILTERS(DimWeek)+TREATAS({[Selected Week Key]}); denominators documented in every measure description. |
| R01 | Regression | No existing measure removed or altered (expression and format) | static | **PASS** | baseline 58 measures: removed=0, expression changed=0, format changed=0; added=118 |
| R02 | Regression | No relationship removed | static | **PASS** | baseline 12 kept; added 4 |
| R03 | Regression | No page lost or reordered; only documented rename | static | **PASS** | 7 pages, order preserved; renamed: {'e2e87abe0a37b616f881': ['Page 1', 'KPI Governance & Readiness']} |
| R04 | Regression | Frozen Consultant Performance Intelligence page: byte-identical + all indirect dependencies unchanged | static | **PASS** | tools/qa/protection_check.py: PROTECTION PASS; 12 checks (hashes, positions, measures, tables, relationships, Power Query, theme, report settings). Other pages were intentionally redesigned. |
| R05 | Regression | No individual consultant score / rating is calculated | static | **PASS** | consultant/accountability score measures or measures using Proposed_Weight: none; AccountabilityFramework is a static reference table only |
| R06 | Regression | Synthetic data cannot be read as actual: provenance shown on page | static | **PASS** | [Data Provenance Status] (from FactKPI[Demo_Flag]) bound to the CPI banner card; trend title notes DEMO history |
| R07 | Regression | Missing data never scored as zero / poor performance | static review | **PASS** | Achievement/rates exclude blank Achievement_Pct (v2.1 logic retained); [Missing KPI Values] is a separate data-state count; register measures return 'Source Not Connected' instead of 0. |
| F01 | Functional (runtime) | Open PBIP in Power BI Desktop without schema-upgrade or load errors | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F02 | Functional (runtime) | All 7 pages load; Consultant Performance Intelligence renders | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F03 | Functional (runtime) | Consultant selection filters profile, KPIs, portfolio, trend, assurance (comparison table intentionally unfiltered) | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F04 | Functional (runtime) | Operation Area / Department / Contractor selection propagates | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F05 | Functional (runtime) | Weekly navigation: Week slicer drives all week-pinned measures; prior week resolves | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F06 | Functional (runtime) | Drill-through: project row -> Project & Contractor Performance filtered to Contract_No; Back button returns | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F07 | Functional (runtime) | Page navigation and visual interactions on all pages | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F08 | Functional (runtime) | Data refresh succeeds (incl. empty optional sources -> 'Source Not Connected') | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F09 | Functional (runtime) | Refresh-time key uniqueness for DimProject / DimConsultant (Model Assurance section D = 0 conflicts) | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F10 | Functional (runtime) | Representative values: CPI 'Achievement (KPI-weighted)' equals Executive Overview 'Current Week Achievement' for same filters | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F11 | Functional (runtime) | Back button icon property (actionButton icon.shapeType) renders | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F12 | Functional (runtime) | New native visual types render: page navigator, matrix drill-down (Area>Department>Project>KPI), 100% stacked status bar | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F13 | Functional (runtime) | Recurrence measures (newly / recurring / persistent / resolved, critical streak) evaluate within acceptable time on full data | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| F14 | Functional (runtime) | Consultant Performance Intelligence looks identical to the approved state (visual comparison with your screenshot) | requires Desktop | **NOT TESTED** | Power BI Desktop / Analysis Services engine not available in the Linux build environment |
| D01 | Data reconciliation | Entity master: 99 Contract_No / 20 consultants / 12 contractors / 4 areas | requires sources | **NOT TESTED** | Source files not in the supplied package (only the PBIP was supplied); model cache.abf is XPress9-compressed and cannot be read without the AS engine. Use Model Assurance section D after refresh. |
| D02 | Data reconciliation | Week 39 workbook audit (20 workbooks, 12,177 rows, 8,514 required, 8,116 entered, 27 ready, 0 evidence) | requires sources | **NOT TESTED** | Source files not in the supplied package (only the PBIP was supplied); model cache.abf is XPress9-compressed and cannot be read without the AS engine. Use Model Assurance section D after refresh. |
| D03 | Data reconciliation | Mandatory KPI baseline (34 KPIs: 11 lagging / 23 leading; readiness 11/4/4/15) | requires sources | **NOT TESTED** | Source files not in the supplied package (only the PBIP was supplied); model cache.abf is XPress9-compressed and cannot be read without the AS engine. Use Model Assurance section D after refresh. |

## Negative controls (proving the checks can fail)

* Schema validator: injecting an unknown property into a visual and into the `.pbip` produced 4/4 FAIL.
* Reference checker: renaming one measure reference and one column reference produced 4 FAIL (all callers found).

* Protection verifier: shifting one Consultant visual by 1 px in a throwaway copy produced FAIL on hash and position checks.

## Runtime acceptance script (to close F01–F11 in Power BI Desktop)

1. Extract the release zip **preserving folders**; open `PDC KPI Dashboard.pbip` (current Desktop, PBIR + TMDL enabled). Record any upgrade/load message.
2. Point `FilePath_Fact_Data` / `FilePath_KPI_Master` / `FilePath_KPI_Governance` at the real sources; **Refresh**. Expect success with the optional CSVs absent.
3. Model Assurance (show hidden page): sections A–C unchanged from v2.1; section D: Distinct Consultant IDs = 20, Distinct Projects = 99, Distinct Contractors = 12, all conflict counts = 0, *Submission Register Connected* = False.
4. Executive Overview, Week39, no project selected: note *Current Week Achievement*. Consultant page, no consultant selected, same week: *Achievement (KPI-weighted)* must be identical (F10).
5. Select one consultant: profile, B-cards, portfolio table, trend, F-cards change; comparison table does **not** filter; clicking a comparison row focuses the page.
6. Change Week: all cards move together; Prior-week cards reflect the previous week.
7. Right-click a portfolio row → Drill through → Project & Contractor Performance: header table shows only that Contract_No; Back button returns.
8. Visit every page; confirm no broken visual and that all visible pages open on Week39.
9. Save in Desktop; re-run `tools/qa/run_all.sh` on the saved folder to confirm Desktop did not have to rewrite anything unexpectedly.
10. Record results in this matrix (change NOT TESTED → PASS/FAIL with screenshot evidence).
