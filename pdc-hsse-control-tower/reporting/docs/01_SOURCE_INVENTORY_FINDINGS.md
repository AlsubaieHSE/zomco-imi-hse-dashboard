# Source inventory and findings (V3.0)

Inspection date: 2026-12-03. Scope: everything available to this build - the repository, its release archives, the
files uploaded to the working session and the Power BI project's local cache. Rule applied throughout: inspect
before building, recover what exists, invent nothing.

## 1. What was inspected and what it holds

| # | Item | What it is | Contract-level consultant data? | Used for V3.0 |
|---|---|---|---|---|
| 1 | Power BI project (repository, commit `1d29145`, V2.4.1) | PBIP: 7 pages, 269 visuals, 177 measures, 16 relationships, 41 Power Query queries/partitions | No - queries and model only | The ingestion contract is re-derived from its Power Query code (`contract.json`); the project itself is not changed |
| 2 | `entity_master/` (repository) | V2.4.1 governed entity master: 20 consultants, 12 fictional contractors + 12-row source map, 4 departments, 4 operation areas, 1,980 project-name catalogue slots (20 groups x 99), `projects_master.csv` header only | No - names and IDs only; no contract numbers, no assignments | Packaged unchanged as the one governed dictionary (02) |
| 3 | `docs/templates/` (repository) | Header-only templates: consultant master, submission register | No | Register schema confirmed identical to the Power Query contract |
| 4 | `releases/` - 5 archives (V2.2, V2.3 Portable, V2.3 Executive, V2.4, V2.4.1) and their verification records | Earlier releases of the same project | No - every archive was searched: 0 `Data_Export.csv`, 0 KPI source workbooks, 0 change logs; the `Data/source` folders are empty placeholders | Only for history; the V2.4.1 archive is the Power BI project to use |
| 5 | Session uploads | The v2.1 PBIP archive as received (147 entries, no CSV/XLSX), a `.pbip` launcher file and one screenshot image | No | Baseline history only |
| 6 | `PDC_KPI_Dashboard.SemanticModel/.pbi/cache.abf` (13.3 MB, local, git-ignored) | Power BI Desktop's import cache from the last local refresh | Unknown and not usable: the file is an XPress9-compressed backup ("This backup was created using XPress9 compression") that cannot be read here (no decompressor; installing packages was not permitted). It is a cache, not an authoritative source, and since V2.4.1 it is known to hold the old placeholder names | Not used |
| 7 | `Data Analysis 1.xlsm` and `app.py` (repository root) | A separate ZOMCO-IMI HSE analytics application (Streamlit) and its 20-sheet data workbook | No - none of its 20 sheets carries the export key columns (Contract_No, KPI_Code, Consultant_ID, Week_No, Reporting_Year, Record_Key) in its first 15 rows | Not used (different system, out of scope) |

## 2. Conclusion

**The contract-level sources do not exist anywhere in the available material.** Specifically missing:
the consultant exports (`source/Consultants/<consultant>/Data_Export.csv`, any week), the KPI master and submission
calendar workbook (`source/PDC_KPI_Dashboard_DEMO.xlsx`) and the KPI direction change log
(`documentation/KPI_Direction_Change_Log.xlsx`). Without them no contract number, consultant-to-contract assignment,
KPI definition, target or week-39 value can be known.

Following the brief, nothing was fabricated. V3.0 is delivered as the **GENERATOR_READY** package: the generator, the
validation tools, the template, the integration architecture, the exact list of missing inputs
(`02_MISSING_INPUTS_REQUEST.md`) and the deterministic execution commands (`03_EXECUTION_COMMANDS.md`).

## 3. What was recovered and is ready to use

| Recovered asset | Source | Where in the package |
|---|---|---|
| Ingestion contract: 27 Data_Export columns + types + grain, 12 register columns + grain + value rules, KPI master / calendar / change-log sheet contracts, 7 entity-master queries | Re-derived from `expressions.tmdl` of the V2.4.1 PBIP; the release gate re-derives it again and requires 0 differences (regression check R23) | `06_Workbook_Generator/pdc_reporting/contract.json` |
| Folder-discovery semantics of the model (recursive, case-sensitive `Data_Export.csv`, `Table.Combine` without de-duplication, `MissingField.UseNull` on the register) | Power Query code | Emulated by `sources.py` / `history.py` |
| Governed entity master (V2.4.1) | Repository | `02_Governed_Entity_Master/` |
| DimProject binding rule (frozen rows first, then catalogue slots per Area x Department) and contractor precedence (source ID, source map, suffix rule) | Power Query code | Replicated by `entities.py`; used by the freeze |
| Workbook file names for week 39 (20 consultants) | Consultant master | `01_Consultant_Workbooks/WORKBOOK_NAME_PREVIEW_W39.csv` (names only) |

## 4. Machine-generated inventory

`05_Validation_and_Reconciliation/SOURCE_INVENTORY.md` (with `source_inventory.json` and `MISSING_INPUTS.md`) is the
output of `python -m pdc_reporting inventory` run against an empty data root plus the packaged master. Run the same
command against the real data root: it must report 0 blocking inputs before `build` will run.
