# PDC Consultant Reporting Workbook Generator (V3.0)

The deterministic tool that connects the governed entity master, the consultant Excel workbooks and the existing
Power BI model:

```
governed entity master (master/*.csv)
   -> consultant workbooks (one per consultant and week)
   -> returned workbooks: read back, validated, consolidated
   -> source/Consultants/<consultant>/Data_Export.csv + Submission_Register.csv (+ source/Evidence/Evidence_Register.csv)
   -> existing Power Query (FactData_Raw, Submission_Register_Raw) -> semantic model -> Control Tower
```

It changes nothing in the Power BI project. It writes exactly the files the V2.4.1 Power Query already reads, in
the contract that is re-derived from the project's own Power Query code (`pdc_reporting/contract.json`).

## Where it runs

* On the P&TS build machine, or in a Claude Code session to which the data root is uploaded.
* **Not** on the laptop that opens the workbooks (Excel only) or refreshes the dashboard (Power BI Desktop only).

Requirements: Python 3.10 or later, `openpyxl` and `XlsxWriter` (`python -m pip install -r requirements.txt`).
LibreOffice is optional: the self-test uses it as an independent formula engine. Tested with Python 3.13,
openpyxl 3.1.5, XlsxWriter 3.2.9 and LibreOffice 24.2.

## Commands

Run from this folder (the one that contains `pdc_reporting`). On Windows `py -m pdc_reporting ...` works the same way.

| Command | Purpose |
|---|---|
| `python -m pdc_reporting selftest --out <Folder>` | End-to-end self-test on a synthetic TEST FIXTURE (25 scenarios and negative controls). Run it first on any new machine. |
| `python -m pdc_reporting inventory --data-root <DataRoot> --out <Folder>` | Checks every input the model and the generator need; writes `SOURCE_INVENTORY.md` and `MISSING_INPUTS.md`. |
| `python -m pdc_reporting master-check --master <DataRoot>/master --out <Folder>` | Integrity of the governed entity master and a preview of the workbook file names. |
| `python -m pdc_reporting routing-draft --data-root <DataRoot> --out <Folder>` | A DRAFT KPI input-routing table for P&TS approval (every row "Pending classification"). |
| `python -m pdc_reporting template --out <Folder> [--data-root <DataRoot>]` | The reusable master template only. |
| `python -m pdc_reporting build --data-root <DataRoot> --week 202639 --out <Folder>` | Freeze the project master, generate one workbook per consultant, read every workbook back, and (when the week exists in the exports) reconcile it field by field. A new week issues blank workbooks. |
| `python -m pdc_reporting consolidate --data-root <DataRoot> --returned <Folder> --week 202640 --out <Folder> [--issue-log <csv>] [--receipt-log <csv>]` | Validate returned workbooks and merge them into a COPY of the data root, with the submission and evidence registers. |

Exit codes: `0` success / PASS, `1` completed with FAIL findings, `2` refused (missing or invalid input).
`--week` is the Week_Key: year x 100 + week number (week 39 of 2026 = `202639`).

## Data root (= the Power BI `pDataRoot` parameter)

```
<DataRoot>/source/Consultants/**/Data_Export.csv          consultant exports, all weeks (required)
<DataRoot>/source/Consultants/**/Submission_Register.csv  submission register (optional)
<DataRoot>/source/PDC_KPI_Dashboard_DEMO.xlsx             '01 KPI Master', '03 Submission Calendar' (required)
<DataRoot>/documentation/KPI_Direction_Change_Log.xlsx    'Change Log' (required)
<DataRoot>/master/*.csv                                   governed entity master (required)
<DataRoot>/master/kpi_input_routing.csv                   approved KPI input routing (optional)
```

The input data root is only read. `build` and `consolidate` write a new folder (`--out`); `--out` must be a new or empty folder.

## Guarantees

* Nothing is invented: no KPI value, target, contract number, assignment, submission date, cut-off or evidence.
  Blank stays blank (never zero). Missing inputs stop the build with exit code 2 and a precise list.
* Deterministic: the same inputs produce byte-identical workbooks (fixed document properties, sorted output).
* Every formula cell carries the value the generator's Python mirror computed; the self-test proves the mirror with
  LibreOffice (independent recalculation of every formula cell) and with a planted wrong value.
* Returned workbooks are accepted only when their formulas are intact, their stored values match a re-computation,
  the week is the issued week, the consultant exists in the master, no contract is claimed by two workbooks and
  (with `--issue-log`) every contract was issued to that consultant.
* No absolute or machine-specific path is written into any output.

## Modules

| Module | Role |
|---|---|
| `contract.py`, `contract.json` | Ingestion contract re-derived from the PBIP Power Query (export, register, KPI, calendar, governance, entity master). |
| `sources.py`, `history.py` | Readers that emulate the Power Query semantics (folder discovery, CSV parsing, types, grain). |
| `entities.py`, `mastercheck.py` | Governed master loader, DimProject binding replica, append-only contract freeze, master checks. |
| `kpis.py` | KPI reference and input routing (approved table only; otherwise "Pending classification"). |
| `model.py` | Builds the per-consultant workbook specification (portfolio, KPI rows, evidence slots). |
| `layout.py`, `workbook.py`, `excelcalc.py` | Workbook layout and formulas, the XlsxWriter writer and the Excel-semantics value mirror. |
| `readback.py` | Reads a workbook back: structure, formula preservation, stored values vs re-computation, export rows. |
| `registers.py` | Submission register (model contract + audit columns), evidence register, workbook summary. |
| `reconcile.py`, `normcheck.py` | Field-level and aggregate reconciliation; emulation of the model's entity normalization checks. |
| `pipeline.py`, `reports.py`, `cli.py` | Commands, QA checks (Q01-Q20), reports, manifest, portability scan. |
| `fixture.py`, `selftest.py`, `recalc.py` | Synthetic TEST FIXTURE, the self-test and the LibreOffice recalculation check. |
