# DATA_INTEGRITY_RECONCILIATION_REPORT — V2.4.1 Entity Master Normalization

| Part | Status |
|---|---|
| Static proof (model definition, this build) | **PASS** |
| Runtime reconciliation (row counts and checksums after refresh) | **NOT TESTED** |

The consultant exports (`Data_Export.csv`) and Power BI Desktop were not available to this build. So no row was refreshed here, and no runtime count is claimed. The reconciliation is built into the model as the query `Entity_Normalization_Check`. Run it once after the first refresh (section 5).

## 1. Requirement → guard → evidence

| Requirement | How V2.4.1 guarantees it | Static evidence |
|---|---|---|
| **No fact-grain change** (rows neither added nor lost) | `FactKPI` reads `FactData_Normalized`. That query only renames 4 columns and adds 6, then removes its temporary columns. Every lookup is a **left outer join against a key made unique first**: `Table.Distinct` on Consultant_Key, Contractor_Key, Source_Key and Department_Key, and `DimProject` distinct on Contract_No. So every fact row matches 0 or 1 row. No step filters, groups or de-duplicates fact rows. | M source in `expressions.tmdl` (`FactData_Normalized`, `fnNormalizeContractors`, `fnNormalizeDepartments`); M lint PASS (41 queries) |
| **KPI values, targets, weeks unchanged** | No normalization step references `KPI_Value`, `Target`, `Achievement_Pct`, `Reporting_Year`, `Week_No`, `Week_Label`, `Due_Date`, `KPI_Code`, `Record_Key` or `Status_Key`. Every later `FactKPI` step is unchanged: the only edit is `Source = FactData_Raw` → `Source = FactData_Normalized`. | `git diff` of `FactKPI.tmdl`: 1 line changed in the partition, 5 column declarations added |
| **Calculations unchanged** | All 177 measures are hash-identical. The 58 original v2.1 measures are identical to the v2.1 baseline. | `VISUAL_GEOMETRY_REGRESSION_REPORT.md` check 3; `regression_check` vs `154140b` |
| **Assignments unchanged** | Contract_No, Consultant_ID and Operating_Area are untouched. The Department code is kept in `Department_Code`. DimProject's area and department assignment is read from the export exactly as before: the catalogue never decides an assignment. A frozen `projects_master.csv` cannot re-assign either, because its assignment columns are not read. | `DimProject` partition; `FULL_PROJECT_MASTER.md` |
| **Relationships and filtering unchanged** | All 16 relationships are identical. None uses a name column: they use KPI_Code, Week_Key, Operating_Area, Contract_No, Consultant_ID, Status keys and dates. | Fingerprint check 4 |
| **Classifications unchanged** | Status, RAG, submission and action statuses are untouched (see above). `DISTINCTCOUNT` over names (departments, contractors) is preserved because every mapping is 1:1. | Entity master check: unique IDs, names and labels |
| **Dimension grain unchanged** | `DimProject`: one row per Contract_No (`Table.Distinct`). `DimConsultant`: one row per Consultant_ID (`Table.Group`). | Partition source; declared columns = query output (26 / 11) |
| **Existing columns unchanged** | 0 removed, 0 retyped. Every pre-existing column block is byte-identical: name, dataType, sourceColumn, formatting and lineage tag. 26 columns were added. | Fingerprint check 5; frozen-page dependency check 5 |
| **Names 1:1, no placeholders** | IDs and names are unique in every master file. The 1,980 catalogue names are unique, and the binding uses each slot once. No governed name contains *demo / test / sample / placeholder / dummy*. | `Tools\entity_master.py --check` PASS |
| **No real company attributed synthetic results** | Contractor names are fictional and marked `(fictional)`. The release gate fails if any reference-list company appears in any master file. | Entity master check |
| **Source files never overwritten** | Exports are read-only. Names are replaced in memory. The exported names are kept in `*_Name_Source` columns. | M source |

## 2. Runtime reconciliation built into the model — `Entity_Normalization_Check` (NOT TESTED)

It compares the as-exported rows (`FactData_Raw`) with the rows `FactKPI` loads (`FactData_Normalized`).

| # | Check | Pass rule | Prototype expectation |
|---|---|---|---|
| 1 | Fact rows (table grain) | Before = After | identical |
| 2 | KPI values entered (non-blank) | Before = After (missing stays missing, never zero) | identical |
| 3 | Sum of KPI_Value | equal (relative tolerance 1e-6, because joins may reorder rows) | identical |
| 4 | Sum of Target | equal | identical |
| 5 | Sum of exported Achievement_Pct | equal | identical |
| 6 | Distinct reporting weeks | Before = After | identical |
| 7 | Distinct Contract_No | Before = After | 99 |
| 8 | Distinct Consultant_ID | Before = After | 20 |
| 9 | Distinct Operation Areas | Before = After | 4 (COA, EOA, SOA, WOA) |
| 10 | Consultant names | names = Consultant_IDs | 20 = 20 |
| 11 | Contractor names | Before = After (1:1) | 12 = 12 |
| 12 | Project names | names = Contract_No | 99 = 99 |
| 13 | Department labels | labels = codes | 4 = 4 |
| 14 | Placeholder entity names after normalization | 0 | 0 |
| 15 | Unmapped / unbound names | 0 | 0 |
| 16 | **Row fingerprint**: every fact row identical apart from display names | 0 differing | 0 |

Row 16 is the strongest check. It sorts and compares, row by row, these fields from both sides: Record_Key, Consultant_ID, Contract_No, area, department code, KPI_Code, year, week, KPI_Value, Target, Achievement_Pct, Due_Date and Demo_Flag, plus the as-exported names, which survive in the `*_Source` columns. It proves that only the display names changed, independent of row order.

## 3. Entity coverage — `Entity_Master_Review` (NOT TESTED)

The query lists one row per consultant, contractor, project, department and area. Each row has the exported value, the governed value, the short name, the provenance, the binding method and a Status:

| Status | Meaning |
|---|---|
| `MAPPED` | Governed name applied |
| `UNMAPPED` | No master row. The name shows `… not in entity master`, `Unbound project …` or `Unmapped contractor …` |
| `COLLISION` | Two different exported contractor names resolve to one Contractor_ID |
| `PLACEHOLDER_REMAINING` | A governed value still contains a placeholder word |

Expected after the first refresh: 20 consultants, 12 contractors, 99 projects, 4 departments and 4 areas, all `MAPPED`.

## 4. Static checks run on this build

| Check | Result |
|---|---|
| Before/after fingerprint (7 pages, 269 visuals, 281 report files, 177 measures, 16 relationships, 22 tables) | **PASS**: geometry identical; 1 authorised report file; 0 measure, relationship or column regressions |
| Power Query lint (syntax and identifier resolution, 41 queries). Negative controls catch a missing comma and an unknown step name | **PASS** |
| Frozen Consultant page: byte-identical page, 49 bound measures, authorised additive table changes only | **PASS** |
| Consultant release gate (60 visuals × 11 attributes, 61 files) | **PASS** |
| PBIR / platform JSON schema validation | **PASS** (0 failures) |
| Report → model and DAX references | **PASS** (0 broken) |
| Portability: only `pDataRoot`; every new reader is rooted in it | **PASS** |
| Entity master check | **PASS** |

## 5. How to run the reconciliation on the laptop (five minutes)

1. Open the PBIP, set `pDataRoot` if needed, and **Refresh**. Refresh is mandatory: the release ships without saved data.
2. **Home → Transform data.** In the Queries pane click **`Entity_Normalization_Check`**. All 16 rows must read `PASS`.
3. Click **`Entity_Master_Review`** and filter **Status ≠ MAPPED**. The result must be empty.
4. Click **`Source_Health`**. Rows 6 and 9–12 (entity master) must read `OK`.
5. If anything fails, send a screenshot of the failing query preview, plus the Detail text, back to Claude Code.

The release may be called reconciled only after steps 2–4 pass on your laptop. Until then this report stays **STATIC PROOF ONLY**.

## 6. Limits of this report

* The prototype expectations (99, 20, 12, 4) are the baselines recorded in earlier releases, not counts measured in this build.
* Checksums are sums. Row 16 adds an order-independent, row-level comparison, so a swap between rows would also be detected.
* `Entity_Normalization_Check` evaluates the same queries `FactKPI` loads. It does not inspect the compressed model after load; that is covered by Model Assurance D after refresh.
