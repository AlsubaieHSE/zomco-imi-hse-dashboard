# QA_REPORT — PDC HSSE Control Tower V2.4 Executive Design Perfection (portable release)

Generated 2026-12-02 09:16 UTC by `Tools/build_release.py` on the staged package.

> **This release is NOT operationally validated.** It has not been opened or refreshed in Power BI Desktop. It may only be called validated after sections 3–5 below are completed successfully on the work laptop.

## 1. Static checks passed

| Check | Result | Evidence |
|---|---|---|
| PBIP launcher → `PDC_KPI_Dashboard.Report`; `definition.pbir` byPath (relative) → SemanticModel | **PASS** | report path `PDC_KPI_Dashboard.Report`, byPath `../PDC_KPI_Dashboard.SemanticModel` |
| All PBIR / platform JSON valid against Microsoft schemas | **PASS** | 284 pass, 0 fail |
| All report → model references and DAX references resolve | **PASS** | 497 field refs, 177 measures |
| DAX / M lexical integrity | **PASS** | 0 issues |
| **No absolute path to any developer machine** (all TMDL/PBIR files) | **PASS** | blocking hits: 0; only literal = pDataRoot default `C:\PDC_HSSE\Data` |
| `pDataRoot` is a real Power Query parameter | **PASS** | meta IsParameterQuery=true, Required |
| Every file-system query resolves through `pDataRoot` | **PASS** | Calendar_Raw, Consultant_Master_Raw, FactData_Raw, KPI_Governance_Raw, KPI_Master_Raw, Submission_Register_Raw, table:Source_Health |
| 58 original measures unchanged (expression + format) | **PASS** | baseline 58, current 177 |
| Release gate: approved Consultant page identical (60 visuals x 11 attributes, 61 files) | **PASS** | tools/qa/consultant_baseline.py verify - packaging aborts otherwise |
| 7 pages preserved, order unchanged | **PASS** | 7 pages |
| Drill-through binding on Project & Contractor Performance | **PASS** | pageBinding type Drillthrough |
| No relationship removed; none bidirectional | **PASS** | 16 relationships |
| User-specific `localSettings.json` excluded | **PASS** | Microsoft PBIP guidance |
| Windows path length (extract to `C:\`) | **PASS** | 129 chars (limit 259) |
| Windows path length (default Extract-All inside Downloads, 20-char user name) | **PASS** | 224 chars |
| ZIP integrity, single top folder `PDC_HSSE`, re-extract hash-identical, launcher + portability re-checked after extract | **PASS** | CRC OK, 391 entries, hash-identical=True, portability after extract=PASS |

## 2. Source files verified

| ID | Expected (under pDataRoot) | Requirement | Included | Verification |
|---|---|---|---|---|
| SRC-01 | `source\PDC_KPI_Dashboard_DEMO.xlsx` | Required | NO | MISSING — not supplied |
| SRC-02 | `documentation\KPI_Direction_Change_Log.xlsx` | Required | NO | MISSING — not supplied |
| SRC-03 | `source\Consultants\<consultant>\Data_Export.csv` | Required (one per consultant; baseline 20) | NO | MISSING — not supplied |
| SRC-04 | `source\Master\Consultant_Master.csv` | Optional | NO | not supplied (optional — refresh does not need it) |
| SRC-05 | `source\Consultants\<consultant>\Submission_Register.csv` | Optional | NO | not supplied (optional — refresh does not need it) |
| SRC-06 | `source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` | Not required (folder anchor only) | NO | not supplied (not needed) |

No source file was supplied, so **no source file could be verified**. At refresh time the `Source_Health` query performs the same sheet/column checks on the laptop.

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

## 4. Refresh tests pending

| ID | Test | Status |
|---|---|---|
| RT-01 | `Source_Health` preview: every Required row = OK | NOT TESTED |
| RT-02 | Full refresh succeeds with optional sources absent | NOT TESTED |
| RT-03 | No `DataSource.NotFound` referencing `C:\Users\af240` or any other previous path | NOT TESTED |
| RT-04 | Privacy-level prompt handled (Organizational) | NOT TESTED |
| RT-05 | `Required Sources Not OK` = 0 after refresh | NOT TESTED |
| RT-06 | Refresh succeeds after moving `PDC_HSSE` to a different folder and only changing `pDataRoot` | NOT TESTED |

## 5. Data reconciliation pending

| ID | Check | Status |
|---|---|---|
| DR-01 | 99 Contract_No / 20 consultants / 12 contractors / 4 areas (Model Assurance D) | NOT TESTED — sources not supplied |
| DR-02 | Week 39 audit: 12,177 rows, 8,514 required, 8,116 entered, 27 ready, 0 evidence | NOT TESTED — workbooks not supplied |
| DR-03 | Mandatory KPI baseline 34 (11 lagging / 23 leading; readiness 11/4/4/15) | NOT TESTED — KPI master not supplied |
| DR-04 | Cross-page equality: CPI Achievement (KPI-weighted) = Executive Overview Current Week Achievement | NOT TESTED — needs refresh |

## Notes

* `cache.abf`: included (v2.1 data cache; stale until refreshed). Before the first refresh, pages may show data the previous developer loaded — this is **not** evidence that your sources work.
* Earlier static matrix (v2.2): {'PASS': 22, 'FAIL': 0, 'NOT TESTED': 17}. Full machine-readable results: `Docs/qa/`.
* ZIP SHA-256 is recorded next to the ZIP in the repository (`releases/PDC HSSE Control Tower V2.4 - Executive Design Perfection.verification.json`).
