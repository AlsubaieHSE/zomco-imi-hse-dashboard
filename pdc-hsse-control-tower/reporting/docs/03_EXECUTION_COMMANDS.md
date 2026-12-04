# Execution commands - from supplied sources to the populated W39 package

Deterministic: the same inputs always produce byte-identical workbooks (proven by self-test S02) and the same reports.
Every command exits `0` on success, `1` when it completed with FAIL findings, `2` when it refused (missing or invalid input).
`<DataRoot>` is the folder holding `source`, `documentation` and `master`; it is only read, never modified.

## 0. Once per machine

```
cd 06_Workbook_Generator
python -m pip install -r requirements.txt
python -m pdc_reporting selftest --out run/selftest
```
Expected: `self-test: PASS (25/25)`. Without LibreOffice: `self-test: PASS WITH NOT TESTED (23/25)` - S08 and S09 are NOT TESTED, never counted as PASS.

## 1. Check the inputs

```
python -m pdc_reporting inventory --data-root <DataRoot> --out run/inventory
python -m pdc_reporting master-check --master <DataRoot>/master --out run/master
```
Expected: `blocking inputs: 0` (exit 0) and `master check: PENDING` (PENDING only because the contract freeze is
done by the build). Anything else: fix the source named in `run/inventory/MISSING_INPUTS.md` and repeat.

## 2. Optional - KPI input routing (P&TS approval)

```
python -m pdc_reporting routing-draft --data-root <DataRoot> --out run/routing
```
P&TS reviews `run/routing/kpi_input_routing_DRAFT.csv`, sets `Input_Route`, scope and `Evidence_Required` per KPI,
writes `Approved` and an `Approval_Reference` on every approved row, and saves it as `<DataRoot>/master/kpi_input_routing.csv`.
Skipping this step is allowed: every KPI then shows "Pending classification".

## 3. Build week 39

```
python -m pdc_reporting build --data-root <DataRoot> --week 202639 --out run/W39
```
Expected console line: `week 202639 (reconstruct): 20 workbook(s); QA PASS; freeze PASS; reconciliation PASS` (the
workbook count is whatever the exports contain for week 39; 20 is the brief's expectation, checked in Q01).

Output `run/W39/`:

| Folder | Content |
|---|---|
| `01_Consultant_Workbooks` | one `CNS-nn_Full_Name_W39.xlsx` per consultant + the master template |
| `02_Governed_Entity_Master` | the master with the frozen `projects_master.csv`, `MASTER_FREEZE_REPORT.md` |
| `03_Submission_and_Evidence` | issue log, reconstructed completeness (not a submission), workbook summary, register schemas |
| `04_Consolidated_Exports/Data` | a complete portable data root: exports merged back by grain + master + KPI files |
| `05_Validation_and_Reconciliation` | `W39_WORKBOOK_QA_REPORT.md` (Q01-Q20), `W39_RECONCILIATION_REPORT.md`, `SOURCE_INVENTORY.md`, JSON records |

Accept only when the QA report shows every check PASS and the reconciliation shows exact business values.

## 4. Package (from the repository - needs the Power BI project for the regression gate)

```
python3 pdc-hsse-control-tower/tools/build_v30_package.py --build-dir <path to run/W39>
```
Produces `releases/PDC_Consultant_Reporting_Package_W39_V3.0.zip` and `.verification.json`. The packager refuses a
build whose QA, freeze or reconciliation is not PASS, a build made from the test fixture, any machine-specific path,
and any Power BI regression. It also recalculates every workbook with LibreOffice when available.

Without `--build-dir` the same command produces the GENERATOR_READY package (this package).

## 5. Power BI (Desktop - not testable in the build environment)

1. Extract the package; open the V2.4.1 Power BI project (unchanged).
2. Home > Transform data > Edit parameters: `pDataRoot` = the extracted `04_Consolidated_Exports/Data` folder.
3. Refresh. Then run the Desktop checks D01-D08 listed in `08_PowerBI_Integration/regression/POWERBI_REGRESSION_REPORT_V3.0.md`.

## Weekly cycle after week 39

See `07_PTS_ADMIN_GUIDE.md`: `build --week 202640` issues blank workbooks; `consolidate --week 202640` validates the
returned workbooks and produces the next data root.
