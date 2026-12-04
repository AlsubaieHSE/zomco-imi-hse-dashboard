# Power BI source integration guide (V3.0)

V3.0 connects the consultant workbooks to the **existing** V2.4.1 Power BI model. No query, table, measure,
relationship, page or visual is changed (regression report: byte-identical project, 7 pages, 269 visuals, 177
measures, 16 relationships). The brief permits additive source changes only when necessary; none was necessary,
because the generator writes exactly the files the existing Power Query already reads.

## 1. End-to-end flow

```
master/*.csv (governed entity master, V2.4.1)
   |                                   \
   v                                    v
consultant workbooks  --(returned)-->  consolidate: read back, validate, merge by grain
(01_Consultant_Workbooks)                   |
                                            v
<pDataRoot>/source/Consultants/<consultant>/Data_Export.csv      -> FactData_Raw -> FactData_Normalized -> FactKPI, DimProject, DimConsultant
<pDataRoot>/source/Consultants/Submission_Register.csv           -> Submission_Register_Raw -> Fact_ConsultantSubmission
<pDataRoot>/master/*.csv                                         -> Entity_*_Raw -> fnNormalizeContractors / fnNormalizeDepartments -> dimensions
<pDataRoot>/source/PDC_KPI_Dashboard_DEMO.xlsx                   -> KPI_Master_Raw -> DimKPI ; Calendar_Raw -> DimWeek
<pDataRoot>/documentation/KPI_Direction_Change_Log.xlsx          -> KPI_Governance_Raw -> DimKPI (approved direction, rated)
<pDataRoot>/source/Evidence/Evidence_Register.csv                (written by V3.0; not read by the V2.4.1 model)
```

"Power Query consolidation" is the existing `FactData_Raw` query: it reads **every** file named exactly
`Data_Export.csv` (case-sensitive, not hidden) at any depth below `source/Consultants` and appends them
(`Table.Combine`). It does not de-duplicate. The generator's `consolidate` command therefore guarantees one row per
grain before Power BI sees the files.

## 2. The export contract (re-derived from the PBIP; regression check R23 requires 0 differences)

`Data_Export.csv`: UTF-8, comma-separated, CSV quoting, header row. Grain: Consultant_ID x Contract_No x KPI_Code x
Reporting_Year x Week_No; Record_Key unique. Dates are written ISO (`yyyy-mm-dd`) and decimals with `.`, because the
query applies no culture.

| Column | Type | Role in the model |
|---|---|---|
| Record_Key | text | unique record key |
| Consultant_ID | text | key to DimConsultant (names come from the governed master) |
| Consultant_Name | text | label (governed full name) |
| Contract_No | text | key to DimProject; drill-through field of Project & Contractor Performance |
| Project_Name, Contractor_Name | text | labels; DimProject binds the governed names |
| Operating_Area, Department | text | area and department codes (normalized by the entity master) |
| Performance_Profile | text | carried from the source |
| KPI_Code | text | key to DimKPI |
| Source_ID | int | KPI source identifier |
| KPI_Name | text | label |
| Reporting_Year, Week_No | int | week key (Reporting_Year x 100 + Week_No) to DimWeek |
| Week_Label | text | label |
| KPI_Value, Target | number | blank stays blank (never zero) |
| Achievement_Pct | number | carried, or derived by the existing rule |
| Status_Key | int | key to DimStatus (1 On Target, 2 At Risk, 3 Critical) |
| RAG_Status | text | label |
| Deficiency, Corrective_Action, Action_Owner, Closure_Status | text | action tracking |
| Due_Date | date | ISO date |
| Source_File | text | lineage: the workbook file name |
| Demo_Flag | text | data provenance flag carried from the source |
| Contractor_ID (additive, last) | text | read by `fnNormalizeContractors` (precedence 1: an ID carried by the export) |

`Submission_Status` is deliberately **not** added to the export: FactKPI would start deriving submission status from
it. Submission tracking goes through the register.

## 3. The submission register contract

`Submission_Register.csv` (one central file written by `consolidate`): the 12 columns Consultant_ID, Contract_No,
Reporting_Year, Week_No, Workbook_Received, Required_Inputs, Completed_Inputs, Evidence_Required, Evidence_Referenced,
Local_Validation_Status, Submitted_DateTime, Workbook_File, followed by audit columns. The query selects the 12 columns
by name (`MissingField.UseNull`), so the audit columns are ignored. Grain: Consultant_ID x Contract_No x
Reporting_Year x Week_No (the project-level denominator of "Expected / Received submissions").

* `Workbook_Received`: Y / N; any other value loads as unknown and is never counted.
* `Required_Inputs`, `Completed_Inputs` stay blank while the KPI routing is pending (no artificial denominator).
* `Submitted_DateTime` comes only from the P&TS receipt log; timeliness without an approved cut-off is
  "Not Defined — Submission Cut-off Pending".
* `Local_Validation_Status`: Ready / Draft / Incomplete / Routing pending, as computed in the workbook.

The Consultant Performance Intelligence page (frozen) reads these facts as they are; it shows **Governance Pending**
for the accountability assessment and calculates no personal consultant score.

## 4. Entity names and normalization

The generator writes the governed names (consultant full name, governed project name and contractor display name) and
the additive Contractor_ID, for every week it writes, so the model's `Entity_Normalization_Check` stays PASS (the
generator emulates the check and the DimProject binding before and after). Names are labels; every join uses IDs:
Consultant_ID, Contract_No, KPI_Code, Week_Key, Contractor_ID.

## 5. Refresh procedure (Power BI Desktop)

1. Open the V2.4.1 project (`PDC KPI Dashboard.pbip`), unchanged.
2. Home > Transform data > Edit parameters > `pDataRoot` = the data root folder (the one that contains `source`,
   `documentation` and `master`). Quotes and a trailing back-slash are tolerated.
3. Refresh. The Source_Health page lists every source and its state.
4. The report opens on week 39 (existing `Default_Reporting_Week_Key = 202639`); later weeks are selected with the
   week slicer. Changing the default week would be a model change and is outside V3.0.

Operational rules:
* Never keep backup copies of `Data_Export.csv` anywhere below `source/Consultants`: the query would add them again.
  Keep whole previous data roots side by side instead (`Data_W39`, `Data_W40`).
* Do not edit `Data_Export.csv` by hand; re-consolidate from the workbooks.

## 6. Desktop acceptance checks (NOT TESTED in the build environment)

| # | Check |
|---|---|
| D01 | The project opens without errors |
| D02 | Refresh with the populated data root completes with 0 errors |
| D03 | Source_Health shows every required source connected |
| D04 | Week-39 visual totals per KPI, consultant and contract equal the V2.4.1 refresh of the same sources |
| D05 | Consultant Performance Intelligence shows Governance Pending; no personal score |
| D06 | Submission facts load; no cut-off shown as "Not Defined — Submission Cut-off Pending" |
| D07 | All 7 pages render; text fits (items marked REQUIRES DESKTOP VALIDATION in the geometry audit) |
| D08 | PDF export of all pages |

Until these are run in Power BI Desktop, no successful refresh is claimed.
