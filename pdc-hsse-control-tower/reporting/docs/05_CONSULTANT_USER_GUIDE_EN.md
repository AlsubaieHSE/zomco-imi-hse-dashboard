# Consultant user guide - weekly HSSE reporting workbook

You receive one workbook per reporting week, prepared for you by P&TS, for example
`CNS-01_Faisal_Ahmed_Al-Qahtani_W39.xlsx`. It lists only the projects assigned to you. Complete it in Excel and
return it to P&TS. The same instructions are inside the workbook (sheet **Instructions**, English and Arabic).

## 1. Before you start

* Open the file in Microsoft Excel (desktop). If Excel shows "Protected View", click **Enable Editing**. The workbook
  contains no macros.
* **Do not rename the file** and do not save it in another format.
* Yellow cells are for you. Grey cells are calculated, white cells are reference data - both are locked.

## 2. Step by step

1. **Overview** - check your name and ID, the reporting week and its dates. The week is set by P&TS and cannot be changed.
2. **Portfolio** - check your assigned projects (Contract_No, project, area, department, contractor). If a project is
   missing or is not yours, tell P&TS - do not add or delete rows.
3. **KPI_Input** - for each project and KPI, type the actual value in **Actual_Value** (numbers only).
   * No value available? Leave the cell **blank** and explain in **Remarks**. A blank is never treated as zero.
   * A real zero (for example, zero incidents) is entered as `0`.
   * Targets, units, directions and definitions are filled from the KPI master and are locked.
   * Where performance needs action, complete **Deficiency, Corrective_Action, Action_Owner, Due_Date** (a date) and
     **Closure_Status**.
   * **Input_Status** tells you the state of each row: "Entered", "Missing - required", "Invalid value", or the route
     ("Central source", "Not applicable", "Not entered (route pending)") when the KPI is not yours to enter.
4. **Evidence_Register** - add one row per supporting document: an Evidence_ID of your choice (unique), the contract,
   the KPI, the type, the **document number or location** (do not attach files), the date and the status. Then, in
   KPI_Input, select that Evidence_ID in **Evidence_Reference**. The register never says "verified": P&TS verifies
   evidence after submission.
5. **Validation** - every check shows a count and a status. Resolve every **FAIL**; the row-level reason is in
   KPI_Input > Row_Validation and Evidence_Register > Entry_Check. INFO and PENDING lines need no action from you.
6. **Overview > Submission readiness** - when it reads **Ready for submission**, save the workbook and send it to P&TS.
   If it reads "Not assessable - input routing pending P&TS approval", send it as well: P&TS has not yet decided which
   KPIs are consultant inputs, so completeness cannot be measured yet.

## 3. Never

* Never type over a grey or white cell, unprotect a sheet, or insert, delete, sort or move rows - the export depends
  on the row order and returned workbooks with altered formulas are rejected.
* Never change the reporting week or reuse last week's workbook for a new week.
* Never enter text in Actual_Value (for example "N/A" or "nil"): leave it blank and use Remarks.

## 4. Questions

| Question | Answer |
|---|---|
| A KPI does not apply to my project. | If P&TS marked it "Not applicable" no value is expected. Otherwise leave it blank, explain in Remarks and tell P&TS. |
| Why is there no score for me? | The workbook reports the performance of your assigned projects and your reporting duties. No personal consultant score is calculated: the accountability framework is "Governance Pending". |
| Why does the cut-off say "Not Defined — Submission Cut-off Pending"? | No approved submission cut-off exists yet, so no submission is classified as late. |
| My evidence says "Not verified - pending P&TS review". | Correct: the workbook records your reference; only P&TS can verify it. |
| Excel shows a different value after I changed an input. | Calculated columns update automatically. Save after Excel has finished calculating. |
| I made a mistake after sending. | Correct the same workbook and send it again; P&TS's consolidation replaces your previous submission for that week - it never adds a duplicate. |
