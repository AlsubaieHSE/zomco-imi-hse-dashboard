# Transformation specification - recovered V2 sources to the V3.0 ingestion contract

Tool: `pdc_recovery` (06_Workbook_Generator/pdc_recovery). Every output field is **COPIED** (recovered cell, unchanged),
**GOVERNED** (replaced by the V2.4.1 master by technical ID), **DERIVED** (computed from copied fields by a named rule) or
**NOT IN SOURCE** (blank, never invented). Field-level tables: `10_Source_Recovery/FIELD_PROVENANCE_Data_Export.csv` and the
`Field_Provenance` sheets of the two reconstructed source workbooks.

## 1. Reading the recovered workbooks

* Values are read from the **input cells** of each project sheet (`<Contract_No>` sheet, rows 12-134, columns A-M), not from
  formula results. Route and mandatory role come from the `KPI Master (Technical)` row each row's formula points to
  (row k of a project sheet = master row k; every reference and KPI name is checked).
* The cached `Data_Export` sheet and the cached `Portfolio Summary` are re-computed from the input cells and compared
  (0 differences); 244,332 formula cells, 0 cached errors.

## 2. Data_Export.csv (one per consultant, `source/Consultants/CNS-nn/`)

| Rule | Detail |
|---|---|
| Grain | Consultant_ID x Contract_No x KPI_Code x 2026 x 39: 12,177 rows, unique |
| Record_Key | DERIVED `{Consultant_ID}\|{Contract_No}\|{KPI_Code}\|{Year}\|{Week:00}` (no key in V2) |
| KPI_Value, Target | COPIED; blank stays blank (556 blanks) |
| Achievement_Pct, Status_Key, RAG_Status | DERIVED with the FactKPI baseline rule (the model recomputes its own from KPI_Value, Target, direction and Is_Rated) |
| Consultant_Name | GOVERNED (equal to the recovered name) |
| Contractor_Name / Contractor_ID | GOVERNED fictional name of the COPIED recovered Contractor_ID |
| Project_Name | COPIED prototype label; the model and the generator bind the frozen governed name |
| Closure_Status | NOT IN SOURCE |
| Demo_Flag | `DEMO` (every recovered sheet is marked prototype / synthetic) |
| Source_File | recovered workbook file name |
| Dropped V2 columns | Project_Status (-> projects_master), Performance_Direction (-> KPI master), Evidence_Reference and Remarks (0 non-blank entries in all 12,177 rows - nothing is lost; Deficiency, Corrective_Action, Action_Owner, Due_Date are also blank in every source row and are carried), Submission_Status (not added - the model would derive submission status from it), Mandatory_* and V2 route columns (-> routing table) |

## 3. Other files

| File | Rule |
|---|---|
| `source/PDC_KPI_Dashboard_DEMO.xlsx` `01 KPI Master` (header row 5) | 123 rows COPIED from KPI Master (Technical); columns without a recovered value blank (Indicator_Nature, Business_Line, Operating_Area, Mapping_Status, Calculation_Method, RAG_Thresholds, Data_Owner, Source_System, Data_Readiness_Score, Readiness_Status) |
| same, `03 Submission Calendar` (header row 5) | weeks 1-52 COPIED from Lists (Technical), year 2026; dates and cut-off NOT IN SOURCE |
| `documentation/KPI_Direction_Change_Log.xlsx` `Change Log` (header row 4) | the recovered **state**, not a change history: Old = New direction (KPI master); Rated_in_RAG from data.json `rated`; Current_Target = target |
| `master/kpi_input_routing.csv` | V2 route mapped: Current Consultant Input and Mixed -> Consultant-entered (V2 counted both); System -> External system; Central -> Central source; Derived -> Calculated. Approval_Status `Recovered V2 - in force for W39` (never `Approved`); Evidence_Required `PENDING` (V2 did not make evidence a readiness condition) |
| `master/projects_master.csv` | V2.4.1 binding (`entities.bind_projects`) of the 99 recovered contracts, frozen once; Project_Status COPIED |
| `source/Consultants/Submission_Register.csv` | one row per recovered project: Workbook_Received Y (present in the recovered package), Required / Completed inputs and readiness recomputed with the V2 workbook formulas, Evidence 0, Submitted_DateTime blank (no receipt log), cut-off "Not Defined" |
| `master/*` other files | the V2.4.1 governed masters, unchanged |

## 4. Not used

* `data.json` weeks 1-38 (prototype trend values) - not native history; not written to the Power BI sources.
* The two recovered `entity_master.json` versions (they differ in `Entity_Source_Type`) and `entity_master.csv`: the
  V2.4.1 governed master is the one dictionary; the recovered ones are superseded and their previous contractor and
  company labels are not shown anywhere (the mapping file cites their original cell instead).

## 5. V3.2 - weeks 1-38 (`pdc_recovery.history`)

Source: `data.json` weeks 1-38 (`SYNTHETIC_HISTORICAL_PROTOTYPE`). Baseline: the accepted V3.1 release ZIP, whose data root is
copied byte-identical; the history is written to `source/Consultants/History_W01-W38/<Consultant_ID>/Data_Export.csv`.
Field table: `11_Historical_Integration/FIELD_PROVENANCE_History.csv`.

| Rule | Detail |
|---|---|
| Grain | one row per data.json project x KPI x week 1-38: 99 x 123 x 38 = 462,726, unique together with week 39 |
| KPI_Value | COPIED: uint16 / `meta.scale[k]`; null code 65535 -> blank (5,845 blanks) |
| Target | COPIED: `kpis[].target` - KPI-level (no weekly target exists in any source); equal to the KPI master for all 123 |
| Achievement_Pct, Status_Key, RAG_Status | DERIVED with the V3.1 rule (KPI master direction); the model recomputes its own |
| IDs, area, department, contractor | COPIED from data.json and checked against the frozen week-39 record (run refused on any difference) |
| Names | GOVERNED: taken from the frozen week-39 record (V2.4.1 consultant, project and fictional contractor names) |
| Performance_Profile, Source_ID, KPI_Name | CARRIED from the frozen week-39 record / KPI master (not week-dependent) |
| Week_Label, Record_Key | DERIVED: `Week<n>`; `{C}|{P}|{K}|{Y}|{W2}` |
| Deficiency, Corrective_Action, Action_Owner, Due_Date, Closure_Status | NOT IN SOURCE - blank |
| Source_File | `data.json - SYNTHETIC_HISTORICAL_PROTOTYPE` |
| Demo_Flag | `DEMO` |
| Not created | submission register rows, evidence rows, receipts, accountability scores, weeks 40-52 |
