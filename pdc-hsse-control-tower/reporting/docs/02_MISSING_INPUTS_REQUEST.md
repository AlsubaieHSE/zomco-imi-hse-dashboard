# Missing inputs request

To turn the GENERATOR_READY package into the populated week-39 package, the following files are needed. Paths are
relative to the data root - the folder the Power BI parameter `pDataRoot` points to.

## A. Required (the build refuses to run without them)

| # | File | Content the generator checks | Why |
|---|---|---|---|
| A1 | `source/Consultants/<consultant folder>/Data_Export.csv` - one per consultant (20 expected), holding **all weeks up to and including week 39** | Exact file name `Data_Export.csv` (case-sensitive). UTF-8, comma-separated, header row with the 27 columns: Record_Key, Consultant_ID, Consultant_Name, Contract_No, Project_Name, Contractor_Name, Operating_Area, Department, Performance_Profile, KPI_Code, Source_ID, KPI_Name, Reporting_Year, Week_No, Week_Label, KPI_Value, Target, Achievement_Pct, Status_Key, RAG_Status, Deficiency, Corrective_Action, Action_Owner, Due_Date, Closure_Status, Source_File, Demo_Flag. Grain: Consultant_ID x Contract_No x KPI_Code x Reporting_Year x Week_No | The only source of contract numbers, consultant-to-contract assignments and week-39 values. It drives the contract freeze, the twenty portfolios and the reconciliation |
| A2 | `source/PDC_KPI_Dashboard_DEMO.xlsx` | Sheet `01 KPI Master` (column names in row 5) and sheet `03 Submission Calendar` (column names in row 5) | KPI names, definitions, directions, targets; the week calendar (week labels, start/end, submission deadline) |
| A3 | `documentation/KPI_Direction_Change_Log.xlsx` | Sheet `Change Log` (column names in row 4) | Approved directions and which KPIs are rated |

What A1 must cover, exactly: the **99 contracts** the V2.4.1 dashboard counts ("of 99 projects"), each with its
Contract_No and its consultant in week 39, for the **20 consultants** of `master/consultants_master.csv` (one
`Data_Export.csv` per consultant), with the week-39 KPI values. `projects_master.csv` is frozen from these rows; none of
the 99 contract records, assignments or values is created by the generator.

These are the same files the Power BI refresh already requires (V2.4.1 `SOURCE_MANIFEST.md`). The governed master
(`master/*.csv`) is already included in this package.

## B. Optional - improve completeness metrics (P&TS decisions, never assumed)

| # | Input | Effect when absent |
|---|---|---|
| B1 | `master/kpi_input_routing.csv` - approved KPI input routing (start from `python -m pdc_reporting routing-draft`; only rows with `Approval_Status = Approved` are used) | Every KPI shows "Pending classification"; reporting completeness is "Not available - input routing pending P&TS approval"; no KPI is counted as a required consultant input |
| B2 | An approved submission cut-off per week (column `Submission_Deadline` of the calendar) | Timeliness stays "Not Defined — Submission Cut-off Pending"; no submission is ever called late |
| B3 | A receipt log (`Consultant_ID, Workbook_File, Received_DateTime`) kept by P&TS when workbooks arrive | `Submitted_DateTime` stays blank (never invented) |
| B4 | Existing `Submission_Register.csv` files, if any were kept | The register starts with the first consolidated week |
| B5 | The original week-39 consultant workbooks, if they exist | Not read by the generator; useful only for P&TS cross-checks |

Not needed: `source/PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` - the model uses only its folder as an anchor.

## C. How to supply them

* **Option 1 - no Python on your laptop.** Zip the data root (`source`, `documentation`, and `master` if it differs from
  this package) and upload it to a Claude Code session together with this request. The build, the checks and the
  final packaging run in the session; you receive the populated package.
* **Option 2 - on a P&TS machine with Python.** Follow `03_EXECUTION_COMMANDS.md`.

Data handling: upload only what you are authorised to share. The populated package and the source files are **not**
committed to the git repository unless you explicitly authorise it; only the generator, documentation and QA
records are versioned.

## D. What happens when an input is wrong

The generator never repairs or substitutes data silently. A missing file or column, a week not in the calendar, a
duplicate record, an unknown consultant or two consultants claiming one contract in the same week stops the build or
fails a named check, with the exact rows listed. The source owner corrects the source; the build is then re-run.
