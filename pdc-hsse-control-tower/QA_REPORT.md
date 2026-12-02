# QA_REPORT — PDC HSSE Control Tower V2.4.1 Entity Normalization (portable release)

Generated 2026-12-02 10:38 UTC by `Tools/build_release.py` on the staged package.

> **This release is NOT operationally validated.** It has not been opened or refreshed in Power BI Desktop. It may only be called validated after sections 3–5 below are completed successfully on the work laptop.

## 1. Static checks passed

| Check | Result | Evidence |
|---|---|---|
| PBIP launcher → `PDC_KPI_Dashboard.Report`; `definition.pbir` byPath (relative) → SemanticModel | **PASS** | report path `PDC_KPI_Dashboard.Report`, byPath `../PDC_KPI_Dashboard.SemanticModel` |
| All PBIR / platform JSON valid against Microsoft schemas | **PASS** | 284 pass, 0 fail |
| All report → model references and DAX references resolve | **PASS** | 496 field refs, 177 measures |
| DAX / M lexical integrity | **PASS** | 0 issues |
| **No absolute path to any developer machine** (all TMDL/PBIR files) | **PASS** | blocking hits: 0; only literal = pDataRoot default `C:\PDC_HSSE\Data` |
| `pDataRoot` is a real Power Query parameter | **PASS** | meta IsParameterQuery=true, Required |
| Every file-system query resolves through `pDataRoot` | **PASS** | Calendar_Raw, Entity_Consultants_Raw, Entity_ContractorSourceMap_Raw, Entity_Contractors_Raw, Entity_Departments_Raw, Entity_OperationAreas_Raw, Entity_ProjectCatalogue_Raw, Entity_Projects_Raw, FactData_Raw, KPI_Governance_Raw, KPI_Master_Raw, Submission_Register_Raw, table:Source_Health |
| 58 original measures unchanged (expression + format) | **PASS** | baseline 58, current 177 |
| Release gate: approved Consultant page identical (60 visuals x 11 attributes, 61 files) | **PASS** | tools/qa/consultant_baseline.py verify - packaging aborts otherwise |
| **V2.4.1 zero-design-change proof:** geometry identical on ALL pages; only the authorised report file changed; measures, relationships and existing columns unchanged | **PASS** | PASS Visual geometry identical on ALL pages; PASS Report files: only the documented, authorised files changed; PASS All existing measures unchanged; PASS Relationships unchanged; PASS No existing column removed or retyped; report files changed: ['PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json'] |
| Power Query (M) lint: every query parses and every identifier resolves | **PASS** | M lint: 41 M queries/partitions parsed, 0 finding(s) -> PASS |
| Governed entity master valid (locked consultant mapping, fictional contractors, no placeholder words, no real company names) | **PASS** | ENTITY MASTER CHECK PASS - 20 consultants (locked mapping), 12 fictional contractors, 12 source-map rows, 4 departments, 4 areas, 1980 catalogue slots in 20 groups, 0 frozen project bindings |
| 7 pages preserved, order unchanged | **PASS** | 7 pages |
| Drill-through binding on Project & Contractor Performance | **PASS** | pageBinding type Drillthrough |
| No relationship removed; none bidirectional | **PASS** | 16 relationships |
| User-specific `localSettings.json` excluded | **PASS** | Microsoft PBIP guidance |
| Windows path length (extract to `C:\`) | **PASS** | 129 chars (limit 259) |
| Windows path length (default Extract-All inside Downloads, 20-char user name) | **PASS** | 217 chars |
| ZIP integrity, single top folder `PDC_HSSE`, re-extract hash-identical, launcher + portability re-checked after extract | **PASS** | CRC OK, 414 entries, hash-identical=True, portability after extract=PASS |

## 2. Source files verified

| ID | Expected (under pDataRoot) | Requirement | Included | Verification |
|---|---|---|---|---|
| SRC-01 | `source\PDC_KPI_Dashboard_DEMO.xlsx` | Required | NO | MISSING — not supplied |
| SRC-02 | `documentation\KPI_Direction_Change_Log.xlsx` | Required | NO | MISSING — not supplied |
| SRC-03 | `source\Consultants\<consultant>\Data_Export.csv` | Required (one per consultant; baseline 20) | NO | MISSING — not supplied |
| SRC-04 | `master\consultants_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 20 row(s), required columns present |
| SRC-07 | `master\contractors_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 12 row(s), required columns present |
| SRC-08 | `master\project_name_catalogue.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 1980 row(s), required columns present |
| SRC-09 | `master\departments_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 4 row(s), required columns present |
| SRC-10 | `master\operation_areas_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 4 row(s), required columns present |
| SRC-11 | `master\projects_master.csv` | Optional (frozen bindings; header-only = catalogue binding) | YES | VERIFIED — 0 row(s), required columns present |
| SRC-12 | `master\contractor_source_map.csv` | Optional (exported name → Contractor_ID) | YES | VERIFIED — 12 row(s), required columns present |
| SRC-05 | `source\Consultants\<consultant>\Submission_Register.csv` | Optional | NO | not supplied (optional — refresh does not need it) |
| SRC-06 | `source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` | Not required (folder anchor only) | NO | not supplied (not needed) |



## 3. Desktop tests pending

| ID | Test | Status |
|---|---|---|
| DT-01 | Open `Project\PDC KPI Dashboard.pbip` from the extracted location without load/upgrade errors | NOT TESTED |
| DT-02 | `pDataRoot` appears under Home → Transform data → Edit parameters and accepts the new folder | NOT TESTED |
| DT-03 | All 7 pages render; Consultant Performance Intelligence renders | NOT TESTED |
| DT-04 | Consultant / Area / Department / Contractor / Week slicers propagate | NOT TESTED |
| DT-05 | Drill-through project → Project & Contractor Performance; Back button returns | NOT TESTED |
| DT-06 | Model Assurance section 1 lists Source_Health | NOT TESTED |
| DT-07 | Consultant Performance Intelligence identical to the approved state (frozen page) | NOT TESTED |
| DT-08 | Page navigator, matrix drill-down and 100% stacked visuals render on the upgraded pages | NOT TESTED |
| DT-09 | V2.4.1: consultants show the approved names (e.g. CNS-01 = Faisal Ahmed Al-Qahtani); no 'Demo' entity name on any page | NOT TESTED |
| DT-10 | V2.4.1: contractors show fictional names marked '(fictional)'; departments show full labels; Project & Contractor Performance project slicer opens on all projects | NOT TESTED |
| DT-11 | V2.4.1: long names (projects up to 60 characters) - check truncation in the 22 entity-name visuals listed in VISUAL_GEOMETRY_REGRESSION_REPORT.md, first the frozen Consultant page profile card (owner decision in that report) | NOT TESTED |

## 4. Refresh tests pending

| ID | Test | Status |
|---|---|---|
| RT-01 | `Source_Health` preview: every Required row = OK | NOT TESTED |
| RT-02 | Full refresh succeeds with optional sources absent | NOT TESTED |
| RT-03 | No `DataSource.NotFound` referencing `C:\Users\af240` or any other previous path | NOT TESTED |
| RT-04 | Privacy-level prompt handled (Organizational) | NOT TESTED |
| RT-05 | `Required Sources Not OK` = 0 after refresh | NOT TESTED |
| RT-06 | Refresh succeeds after moving `PDC_HSSE` to a different folder and only changing `pDataRoot` | NOT TESTED |
| RT-07 | V2.4.1: `Source_Health` entity-master rows (consultants, contractors, project catalogue, departments, operation areas) = OK | NOT TESTED |

## 5. Data reconciliation pending

| ID | Check | Status |
|---|---|---|
| DR-01 | 99 Contract_No / 20 consultants / 12 contractors / 4 areas (Model Assurance D) | NOT TESTED — sources not supplied |
| DR-02 | Week 39 audit: 12,177 rows, 8,514 required, 8,116 entered, 27 ready, 0 evidence | NOT TESTED — workbooks not supplied |
| DR-03 | Mandatory KPI baseline 34 (11 lagging / 23 leading; readiness 11/4/4/15) | NOT TESTED — KPI master not supplied |
| DR-04 | Cross-page equality: CPI Achievement (KPI-weighted) = Executive Overview Current Week Achievement | NOT TESTED — needs refresh |
| DR-05 | V2.4.1 `Entity_Normalization_Check`: all 16 rows PASS (rows, values, checksums, weeks, keys, 1:1 names, 0 placeholders, row fingerprint) | NOT TESTED — needs refresh |
| DR-06 | V2.4.1 `Entity_Master_Review`: no UNMAPPED / COLLISION / PLACEHOLDER_REMAINING row | NOT TESTED — needs refresh |
| DR-07 | V2.4.1 freeze `Entity_Project_Master` (99 rows) as `Data\master\projects_master.csv`; next refresh: every binding method = Frozen | NOT TESTED — needs refresh |

## Notes

* `cache.abf`: not included (deliberate, V2.4.1): the previous cache held the placeholder entity names; the report opens without data until the first refresh. **Refresh is mandatory**: until then the pages are empty. The model has no saved data, so nothing on screen predates your own refresh.
* Earlier static matrix (v2.2): {'PASS': 25, 'FAIL': 0, 'NOT TESTED': 19}. Full machine-readable results: `Docs/qa/`.
* ZIP SHA-256 is recorded next to the ZIP in the repository (`releases/PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization.verification.json`).
