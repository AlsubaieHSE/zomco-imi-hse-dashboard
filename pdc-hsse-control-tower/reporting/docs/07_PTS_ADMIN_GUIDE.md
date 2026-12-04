# P&TS administrator guide - consultant reporting cycle

Audience: the P&TS administrator who issues, collects and consolidates the consultant workbooks and refreshes the
Control Tower. Commands run on the P&TS build machine (Python 3.10+, see `06_Workbook_Generator/README.md`) or in a
Claude Code session; the laptop that opens the workbooks or refreshes Power BI needs no Python.

## 1. Folder discipline

* Keep one data root per consolidated week, e.g. `Data_W39`, `Data_W40`. A command never modifies its input data root;
  `build` and `consolidate` write a new `--out` folder. Promote a new data root only after its report is PASS, and keep
  the previous one - nothing is overwritten.
* Keep the returned workbooks exactly as received, one folder per week (`returned_W40`).
* Populated data roots, workbooks and registers are operational data: store them on the controlled P&TS share. Do not
  commit them to the git repository unless that is explicitly authorised.

## 2. One-time set-up

1. `python -m pdc_reporting selftest --out run/selftest` - must end `PASS`.
2. `python -m pdc_reporting master-check --master <DataRoot>/master --out run/master` - must not be FAIL.
3. **KPI input routing** (decides which KPIs consultants must enter):
   `python -m pdc_reporting routing-draft --data-root <DataRoot> --out run/routing`, review every row of
   `kpi_input_routing_DRAFT.csv` with the KPI owners, set `Input_Route` (Consultant-entered, Central source, Calculated,
   Not applicable, External system), `Applies_To_Operation_Area` / `Applies_To_Department` (blank or ALL = everywhere,
   otherwise `;`-separated codes), `Evidence_Required` (Y/N), then `Approval_Status = Approved` and an
   `Approval_Reference`, and save it as `<DataRoot>/master/kpi_input_routing.csv`. Rows not marked Approved are ignored.
   Central KPIs are never transferred to consultants.
4. **Submission cut-off**: only an approved cut-off may be entered (column `Submission_Deadline` of the
   `03 Submission Calendar` sheet). Without it every timeliness status is "Not Defined — Submission Cut-off Pending".
5. **Receipt log**: keep `receipt_log.csv` with `Consultant_ID, Workbook_File, Received_DateTime` (`yyyy-mm-dd hh:mm`)
   for every workbook you receive. It is the only source of `Submitted_DateTime`; nothing is invented.

## 3. Weekly cycle

| Step | Command / action | Check |
|---|---|---|
| 1. Issue | `python -m pdc_reporting build --data-root Data_W39 --week 202640 --out issue_W40` | Console `(issue)`, `QA PASS`. `01_Consultant_Workbooks` holds one blank workbook per consultant with contracts in the latest week; `03_Submission_and_Evidence/W40_Workbook_Issue_Log.csv` records who received which contracts |
| 2. Distribute | Send each consultant only their own workbook | Do not rename files |
| 3. Receive | Save returned files unchanged in `returned_W40`; add a line to the receipt log | |
| 4. Consolidate | `python -m pdc_reporting consolidate --data-root Data_W39 --returned returned_W40 --week 202640 --issue-log issue_W40/03_Submission_and_Evidence/W40_Workbook_Issue_Log.csv --receipt-log receipt_log.csv --out consolidated_W40` | Exit 0 and `W40_CONSOLIDATION_REPORT.md`: rejected workbooks with reasons; post-checks all 0 (duplicates, other rows lost or changed, workbook rows not written exactly); register and evidence register without issues |
| 5. Return rejections | Send each rejected workbook back with the reason (table below) | |
| 6. Promote | `consolidated_W40/04_Consolidated_Exports/Data` becomes `Data_W40` | Keep `Data_W39` |
| 7. Refresh | Power BI Desktop: `pDataRoot` = `Data_W40`, refresh | Desktop checks D01-D08 |

Late or corrected workbooks: re-run step 4 for the same week with **all** returned workbooks of that week, into a new
`--out` folder. Each consultant's rows for the week are replaced, never duplicated; other consultants and weeks are
untouched (self-test S03, S06). Consultants listed in the issue log without a returned workbook get
`Workbook_Received = N` rows.

## 4. Rejection reasons

| Reason in the report | Meaning | What the consultant does |
|---|---|---|
| `formula_preservation: ... no longer hold the generator formula` | A calculated cell was typed over | Re-enter the inputs in the originally issued workbook |
| `cached_values: ... differ from a re-computation` | Saved without recalculating, or edited by a tool that does not calculate | Open in Excel, let it calculate, save, send again |
| `issued for week ..., not ...` | Workbook of another week | Send the workbook issued for this week |
| `reporting week changed in the workbook (V07)` | The week was altered | Use the issued workbook unchanged |
| `second workbook for ...` | Two files from one consultant | P&TS keeps the right one in the folder and re-runs |
| `contracts not issued to ...` / `already consolidated for another consultant` | Portfolio does not match the issue log | P&TS checks the assignment; re-issue if needed |
| `consultant ... is not in the governed master` | Unknown Consultant_ID | P&TS checks the master |

## 5. Evidence

* Consolidation writes `source/Evidence/Evidence_Register.csv` in the new data root. Consultant rows always carry
  `Verification_Status = Not verified - pending P&TS review`.
* P&TS verifies by setting `Verification_Status` (e.g. `Verified` or `Rejected`) **with** `Verified_By` and
  `Verified_Date`. A row marked verified without a verifier fails the register check.
* Known limitation: re-consolidating a week replaces that consultant's evidence rows for the week, including
  verification entries. Verify a week's evidence after its last re-submission, or re-apply the verification.
* Synthetic evidence exists only in the self-test fixture and is labelled `SYNTHETIC - illustrative only`.
* The V2.4.1 model reads the evidence counts through the submission register; it does not read the evidence register
  itself (a future additive query, not part of V3.0).

## 6. Master data changes

* Consultants, contractors, departments, areas and the name catalogue change only in the governed master files.
  Consultant company stays blank unless an authoritative source supports it.
* `projects_master.csv` is append-only: a contract keeps its frozen names once frozen. New contracts are frozen by the
  next build; existing rows are never rewritten.
* A contract reported by two consultants in its latest week is excluded from issuing and reported (no automatic
  choice): resolve the assignment in the source, then re-run.
* Portfolio changes are never made inside a workbook (the portfolio is locked). A new week is issued with the
  contracts and assignments of the latest consolidated week. Adding a contract, moving it to another consultant or
  closing it therefore needs an authoritative assignment record approved by P&TS; that procedure is not defined yet
  (V3.0 known limitation - the generator never assigns a contract by itself).

## 7. Troubleshooting

| Symptom | Action |
|---|---|
| `refused: required sources missing or invalid` (exit 2) | Read `05_Validation_and_Reconciliation/SOURCE_INVENTORY.md` in the `--out` folder |
| `refused: reporting week ... is not in the submission calendar` | Add the week to the calendar source (approved weeks only) |
| `refused: output data folder already exists` | Use a new, empty `--out` folder |
| QA FAIL in a build | `W..._WORKBOOK_QA_REPORT.md` names the failing check (Q01-Q20) and the rows |
| Self-test S08/S09 NOT TESTED | LibreOffice is not installed - optional; install it on the build machine to run the independent recalculation check |
