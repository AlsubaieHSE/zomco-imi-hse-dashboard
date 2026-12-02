# 02 · Technical Change Log

## V2.4.1 Entity Master Normalization

See `TECHNICAL_CHANGE_LOG.md` (project root).

## V2.4 Executive Design Perfection (git `e61317a`)

**Base:** V2.3 Executive Experience Upgrade, commit `42abcf1`.
**Approved-baseline checkpoint:** commit `47a3dbb` (local tag `cpi-approved-v2.2`).
**Full history:** `docs/02_Technical_Change_Log.md`.

### Consultant Performance Intelligence: NOT modified

* **Investigation (owner-confirmed):** the approved version is v2.2 (sections A–G). It was byte-identical in every commit and release, so restoration was a **verified re-baseline**. See `CONSULTANT_RESTORATION_REPORT.md`.
* **New baseline and gate:**
  - `CONSULTANT_APPROVED_BASELINE.json` fingerprints 60 visuals × 11 attributes and 61 files.
  - `tools/qa/consultant_baseline.py` checks it.
  - `tools/build_release.py` **refuses to package** on any difference. Proven with 1 px and 1 pt negative tests.
* **Text-visibility fixes:** deferred by your decision ("verify first"). 22 static predictions are listed for Desktop inspection.

### Semantic model (additive only; no existing measure, relationship, Power Query or source change)

| Object | Change |
|---|---|
| `ExecFocusPrompt` (new, disconnected calculated table) | 6 recommendation topics, so prompts render in a wrapping table |
| `[Focus Prompt]` (new measure) | One analytical recommendation per topic; blank hides the row. Restates measured facts; **not** recorded decisions or policy. |
| Existing 176 measures | Unchanged. Protection check: 0 changed. |

### Report pages (all except the frozen page)

| Page | Change |
|---|---|
| All six | **Page-navigator visual removed** (its buttons truncate "Consultant Performance Intelligence"). Banner row uses the **approved geometry** (y 76, h 46, note 620 + provenance 632). First section at y = 126. Section rhythm is 8 px; card gap 4 px; panel gap 8 px; margins 12 / 1268. Header subtitle ends with **"Release V2.4"**. |
| Executive Overview | Headline on its own full-width row (10 pt). Primary tiles 4 × 2 at 311 px, so context lines fit. Recommendations moved from a one-line card to a wrapping table. |
| Operation Area Performance | Slicer header "Focus area" (was predicted to truncate). Equal 4-bar comparison row. COA preset and NoFilter scope kept. |
| Project & Contractor Performance | Header slicers aligned to y = 8 (position only). Profile 2 × 3 equal cards at 416 px. Health row 6 equal cards; the text trend card was replaced by trend colour on the like-for-like card. Drill-through and Back are unchanged. |
| Risk & Exceptions | Header slicers aligned to y = 8 (position only). Approved banner. Equal rows and grids. |
| KPI Governance & Readiness | Approved banner, with the mandatory-framework warning shortened (meaning preserved). Equal governance-card row. |
| Model Assurance (hidden) | Approved banner. Integrity grid 6 × 3 and QA-gate grid 5 × 2 on the 4 px gap. All check cards and bindings kept. |

### Tooling and deliverables

* **New tools:**
  - `tools/design_system.py` → `DESIGN_SYSTEM.json`, with tokens measured from the approved page.
  - `tools/build_pages_v24.py` (token-driven page builder with a frozen-page write guard).
  - `tools/qa/visual_audit.py` → `VISUAL_GEOMETRY_AUDIT.json` (geometry and static text fit).
  - `tools/qa/page_qa_report.py` → `PAGE_BY_PAGE_VISUAL_QA.md`.
  - `tools/qa/consultant_baseline.py` (baseline and release gate).
* **Documents:** `DESIGN_SYSTEM_GUIDELINES.md`, `CONSULTANT_RESTORATION_REPORT.md`, `EXECUTIVE_REPORTING_SPECIFICATION.md`, `PDF_EXPORT_ACCEPTANCE_CHECKLIST.md`, `POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md` (replaces `DESKTOP_ACCEPTANCE_CHECKLIST.md`), `PRESENTATION_NOTES_AR.md`.

### Static results at release

| Check | Result |
|---|---|
| Consultant gate | PASS (0 issues) |
| Geometry | PASS on all 7 pages |
| Predicted truncations (editable pages) | 0. The frozen page has 22, pending your Desktop inspection. |
| Schema | 0 failures |
| References | 0 broken (177 measures) |
| Portability | PASS (`pDataRoot` unchanged) |
| Formatting properties | 1 unconfirmed: the pre-existing Back-button icon |

**Pending Power BI Desktop validation:** rendered text and ellipses, chart rendering, dynamic text, PDF export, interactions, refresh.

## V2.3 Executive Experience Upgrade (builds on v2.3 Portable, git `be7db49`)

**Frozen:** Consultant Performance Intelligence, `pages/a91c7e26b53d405fb183`. All 61 files are byte-identical. See `CONSULTANT_PAGE_PROTECTION_REPORT.md`.

| Area | Change |
|---|---|
| Semantic model | **+47 measures, additive only** (`tools/exec_measures.py` plus 2 project measures), in display folder `Executive Experience\…`. Groups: recurrence (newly / recurring / persistent / resolved critical, status improved / deteriorated, recurrence class, critical streak, prior-2-week key); normalised portfolio (unassessed, not-rated share, reporting coverage, attention share, share of critical exposure, headline); card context lines; project profile; KPI governance (catalogue, governed, not rated, gaps, readiness, coverage, governance and data state, governed-only achievement). **No existing measure, table, relationship, Power Query expression, theme or report setting changed.** |
| Executive Overview | Rebuilt as the Executive Command Center (44 visuals). See 08 §1. |
| Operation Area Performance | Rebuilt as Regional Intelligence (22 visuals). The COA focus preset is kept, with NoFilter on the comparison visuals. See 08 §2. |
| Project & Contractor Performance | Rebuilt as Project Intelligence (37 visuals). The drill-through binding, Back button, area and project slicers are unchanged. See 08 §3. |
| Risk & Exceptions | Rebuilt as the escalation view (33 visuals). The consultant, area and project slicers are unchanged. See 08 §4. |
| Page 1 (hidden scratch) | Same id and position; renamed **KPI Governance & Readiness** and made visible (25 visuals). Scatter kept. See 08 §5. |
| Model Assurance (hidden) | Reorganised into a 6-section control room (51 visuals). Every existing check card kept. See 08 §6. |
| `pages.json` | `activePageName` set to Executive Overview. Page order unchanged. |
| New visual types | `pageNavigator`, `pivotTable` (matrix), `hundredPercentStackedBarChart`. Only formatting properties confirmed by schema, base theme or same-family baseline usage are emitted. |
| Tooling | `tools/build_exec_pages.py` refuses any write inside the frozen page. `tools/qa/protection_check.py` (12 direct and indirect checks; negative control proven). Layout check extended with interaction-reference and clipping heuristics. The release builder produces the requested ZIP name. |

**Removed visuals:** only on non-frozen pages, and every one was superseded:
- **Executive Overview:** `e0a2…0001`, `9de6…`
- **Operation Area:** cards `c1`–`c5`, KPI table `k1`
- **Project:** header fact table `…0010`, status bar `…0031`
- **Page 1:** 4 unpinned cards and the status bar


## Release v2.3 — portable corrective release

**Defect fixed (P-01, blocker for the iPad → Teams → laptop workflow).** The model read its sources from three hard-coded text queries pointing at one developer's profile:

- `FilePath_KPI_Master = "C:\Users\af240\Downloads\PDC_KPI_Project_Step1\source\PDC_KPI_Dashboard_DEMO.xlsx"`
- `FilePath_Fact_Data` (also used to locate `source\Consultants`)
- `FilePath_KPI_Governance`

These were plain queries, not parameters, so they were not even listed under *Edit parameters*.

| Change | Detail |
|---|---|
| New parameter `pDataRoot` (Text, required) | Default `C:\PDC_HSSE\Data`. It is the only machine-specific setting. |
| New `DataRoot` | Normalises `pDataRoot`: trims quotes and spaces, drops a trailing `\`. Raises a readable `PDC.Config` error if the parameter is empty. |
| `FilePath_KPI_Master`, `FilePath_Fact_Data`, `FilePath_KPI_Governance` | Now `DataRoot & "\source\…"` / `"\documentation\…"`. Lineage tags are kept. The source queries **KPI_Master_Raw, Calendar_Raw, KPI_Governance_Raw and FactData_Raw are unchanged**. |
| New `FolderPath_Consultants`, `FilePath_Consultant_Master` | The v2.2 optional sources now use the central configuration. |
| New table `Source_Health` (+ measure `Required Sources Not OK`) | Checks every source's folder, file, sheet and required columns. The requirements are generated from the real queries by `tools/build_source_health.py`. The query never fails. It is shown in Model Assurance section E. |
| Release tooling | `tools/build_release.py` stages and verifies the portable ZIP. `tools/qa/portability_check.py` checks the path dependency graph. `release_templates/` holds the setup and data READMEs. |
| Package | Single top folder `PDC_HSSE\` containing `Project\`, `Data\` (= pDataRoot), `Docs\` and `Tools\`. `localSettings.json` (user-specific) is excluded. `cache.abf` is carried and labelled stale. |

Not changed: every report page except Model Assurance (section E added), all 58 original measures, and every relationship.

# Release v2.2 (CPI)

**Baseline:** v2.1 REISSUED 2026-12-01, git commit `154140b`.
**Release:** v2.2. Every change is reproducible from two scripts:
- `tools/cpi_measures.py`: the measure layer
- `tools/build_cpi_page.py`: the report changes

To compare the release with the baseline at any time, run `git diff 154140b -- pdc-hsse-control-tower`.

## 1. Files changed

| File | Change |
|---|---|
| `SemanticModel/definition/expressions.tmdl` | **+2 queries** (`Consultant_Master_Raw`, `Submission_Register_Raw`). Both are optional and fail-safe to empty typed tables. `Default_Reporting_Week_Key` changed from 202636 to **202639**. |
| `SemanticModel/definition/model.tmdl` | `ref table` added for the 3 new tables; query-order annotation extended. |
| `SemanticModel/definition/relationships.tmdl` | **+4 relationships**, all single-direction many-to-one. |
| `SemanticModel/definition/tables/DimProject.tmdl` | Unique-key hardening. Added columns `Department`, `Contractor_Name`, `Project_Verification_Status`, and hidden QA columns `Primary_Consultant_ID`, `Consultant_Assignment_Count`, `Attribute_Variant_Count`. The 3 original columns and their lineage tags are unchanged. |
| `SemanticModel/definition/tables/DimConsultant.tmdl` | **New.** |
| `SemanticModel/definition/tables/Fact_ConsultantSubmission.tmdl` | **New.** |
| `SemanticModel/definition/tables/AccountabilityFramework.tmdl` | **New.** Static reference table. |
| `SemanticModel/definition/tables/Measure.tmdl` | **+70 measures** appended. The 58 existing measures are byte-identical. |
| `Report/definition/pages/a91c7e26b53d405fb183/**` | Consultant Performance Intelligence page rebuilt: 60 visuals, 1280 × 1720 canvas, FitToWidth. |
| `Report/definition/pages/c162e60030ed50058770/page.json` | Drill-through binding on `DimProject[Contract_No]`. |
| `Report/.../c162e60030ed50058770/visuals/cpi22dt0000000000k01` | **New** Back button. |
| `Report/.../c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80002` | Stored **EOA** preset removed. |
| `Report/.../c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80004` | Saved week changed Week7 → Week39. |
| `Report/.../845358614650a1624700/visuals/8af12ebd41d80228c716` | Saved week changed Week38 → Week39. |
| `Report/.../845358614650a1624700/visuals/{5 cards}` | Height 108 → 84 to remove the overlap with card row 2 (H-06). |
| `Report/.../1d14f92274e72e0e1204/visuals/a0c1e2000000000000s2` | Saved week changed Week19 → Week39. |
| `Report/.../b3e7f1a2c4d5e6f708192a/**` (Model Assurance, hidden) | Canvas height 720 → 950. Added section D, *Entity & Reporting-Assurance Governance*: 12 QA cards. |
| `tools/**`, `docs/**`, `.gitignore`, `README.md` | New. |

Not changed:
- `FactKPI`, `DimKPI`, `DimWeek`, and every other table and query (FactKPI's M is untouched).
- The theme.
- `report.json`.
- The pages Operation Area Performance (except its saved week), Risk & Exceptions, and Page 1.
- The `.pbip` and `.pbir` files.

## 2. Relationships added

| From (many) | To (one) | Direction | Purpose |
|---|---|---|---|
| `FactKPI[Consultant_ID]` | `DimConsultant[Consultant_ID]` | Single | Consultant → KPI assessments |
| `Fact_ConsultantSubmission[Consultant_ID]` | `DimConsultant[Consultant_ID]` | Single | Consultant → submissions |
| `Fact_ConsultantSubmission[Contract_No]` | `DimProject[Contract_No]` | Single | Project → submissions |
| `Fact_ConsultantSubmission[Week_Key]` | `DimWeek[Week_Key]` | Single | Week → submissions |

No bidirectional relationship was introduced. The Consultant slicer reaches `FactKPI` directly through `DimConsultant`.

## 3. Measures

70 new measures, catalogued in `A1_Measure_Catalogue.md`, each with its numerator, denominator and data-state rule. The main design choices:

- **Week pinning.** Every `Week …` measure wraps the *existing* governed measure (`On Target Rate`, `Critical Rate`, …) in the pattern already used by `Current Week Achievement`: `REMOVEFILTERS(DimWeek) + TREATAS({[Selected Week Key]})`. This removes the v2.1 inconsistency between pinned and unpinned measures (H-09d).
- **Two achievement aggregations, side by side.**
  - `Current Week Achievement` (existing, KPI-weighted) keeps the numbers consistent with the other pages.
  - `Portfolio Achievement (Project-Weighted)` (new, **provisional**) gives each project equal weight.
- **Like-for-like weekly change.** It compares only project × KPI pairs that were rated in *both* weeks, so newly available or missing data cannot show up as improvement or deterioration. The pair coverage is shown alongside it.
- **Reporting assurance has three denominators that are never mixed:**
  - expected submissions
  - required inputs
  - required evidence

  Export-based completeness is shown separately, with "exported rows" as its denominator.
- **Data-state labels** are text, never fabricated zeros:
  - `Source Not Connected`
  - `Not Defined - Submission Cut-off Pending`
  - `Not measurable - no submission timestamps`
- **No score.** There is no consultant score or rating measure; QA test R05 checks this automatically.

## 4. Visuals: Consultant Performance Intelligence

| Section | Visuals | Notes |
|---|---|---|
| Header | Title and subtitle, plus slicers for **Consultant** (`DimConsultant`, single-select, KPI Assessments ≥ 1), Operation Area, **Department**, **Contractor**, and Reporting Week (single-select, Week39) | Department and Contractor slicers are new. Consultant slicer re-bound from `FactKPI[Consultant_Name]` to `DimConsultant[Consultant_Name]`. |
| Banner | Scope statement (portfolio, not personal rating) and the `Data Provenance Status` card | Reuses textbox `c8e7…` |
| A Profile | 9 cards: name (primary), company (supplementary), ID (muted), assigned and reporting projects, areas, departments, week, reporting status | Replaces the v2.1 identity table `…0010` |
| B Performance | 9 cards plus a definitions footnote | Reuses cards `…0021`–`…0025` |
| Focus | `Management Focus` card | Rule-based prompts restating measured facts; not policy |
| D Portfolio | Project table with 15 columns, attention status and trend colour-coded, sorted by critical rate | Drill-through source. Reuses `…0040`. |
| E Weekly | Two-line trend (achievement and critical rate), 8 movement cards, "Indicators under pressure" table | Reuses `…0030` |
| F Assurance | 4 export-based cards and 5 register-based cards, plus a denominators footnote | New |
| C Comparison | Consultant table sorted **by name** (not ranked), with portfolio size and coverage shown | Replaces the ranking bar chart `…0031`. The Consultant slicer has **NoFilter** on this table. |
| G Actions & governance | Corrective-action table (reuses `…0050` and its original filter), a "Governance Pending" banner, and the proposed-framework table | New |

## 5. Known limitations

Each limitation below maps to a NOT TESTED item in the QA matrix.

1. **No runtime validation.** Nothing has been opened, rendered or refreshed in Power BI Desktop, so items F01–F11 are open.
2. **No data reconciliation.** The source workbooks were not supplied, so items D01–D03 are open.
3. **No real register data yet.** `Fact_ConsultantSubmission` and `Consultant_Master` are *contracts*. Until those CSV files exist, the page truthfully shows "Source Not Connected" and "Not provided in source".
4. **Optional sources fail silently.** Both optional queries use `try … otherwise` to return an empty table. A malformed file will therefore look like a missing file. Model Assurance section D makes this visible: *Consultants Without Master Record = all* and *Submission Register Connected = False*.
5. **Dimension keys are case-sensitive in M.** Power Query grouping is case-sensitive, while the engine's relationships are not. Two IDs that differ only by letter case would still collide at refresh. Data-entry discipline is required; see backlog B-07.
6. **One property is runtime-unverified.** The Back button's `icon.shapeType` property could not be confirmed (F11). If it is ignored, the button still navigates back.
