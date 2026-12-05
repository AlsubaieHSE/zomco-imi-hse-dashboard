# V3.3.1 Entity Resolution Hotfix - installation, refresh, verification and rollback

You do **not** need to download the 10 V3.3 archives again. This hotfix replaces 3 files of the Power BI project and adds a
`V3.3.1_Hotfix` folder (documents, rollback copies, QA scripts).

## 1. Install (2 minutes)
1. **Close Power BI Desktop.** Close any `.csv` from the `master` folder that is open in Excel.
2. Extract `PDC_HSSE_V3.3.1_Entity_Resolution_Hotfix.zip` into the **same parent folder** you used for V3.3 (recommended:
   `C:\PDC`). Use right-click > *Extract All...* > destination `C:\PDC`.
   The ZIP contains the top folder `PDC_HSSE_Executive_Control_Tower_V3.3`, so its files land on top of your installation.
3. When Windows asks, choose **"Replace the files in the destination"**. Exactly 3 files are replaced:
   - `01_PowerBI_Project\PDC_KPI_Dashboard.SemanticModel\definition\expressions.tmdl`
   - `01_PowerBI_Project\PDC_KPI_Dashboard.SemanticModel\definition\model.tmdl`
   - `01_PowerBI_Project\PDC_KPI_Dashboard.SemanticModel\definition\tables\Source_Health.tmdl`

## 2. Refresh
1. Open `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\01_PowerBI_Project\PDC KPI Dashboard.pbip`.
2. *Home > Transform data > Edit parameters*: set `pDataRoot` to the folder that contains `master`, `source` and
   `documentation`:
   `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\02_Data_V3.2`
   No trailing `\`; quotes from *Copy as path* are tolerated.
3. *File > Options and settings > Data source settings*:
   - remove old entries that point to other PDC folders (*Clear Permissions*);
   - select the `02_Data_V3.2` folder entry > *Edit Permissions* > Privacy Level **Organizational**.
   If Desktop asks "Information is required about data privacy", choose **Organizational** for the folder.
4. *Home > Refresh*.

## 3. Verify (owner acceptance - not yet performed by the developer)
| # | Where | Expected |
|---|---|---|
| 1 | Consultant slicer (Consultant Performance Intelligence page) | Full names, e.g. **Faisal Ahmed Al-Qahtani** (CNS-01), **Abdullah Fawaz Al-Harbi** (CNS-02), **Khalid Mohammed Al-Dosari** (CNS-03). No item ends with "not in entity master" |
| 2 | *Transform data* > query `Entity_Resolution_Gate` | 6 rows, all **PASS**: Consultant 20/20, Consultant names on KPI rows 20/20, Project 99/99, Contractor 12/12, Department 4/4, Operation area 4/4; `Unresolved` = 0 and `Fallback_Names` = 0 on every row |
| 3 | *Transform data* > query `Entity_Normalization_Check` | All 16 rows PASS (row 15 "Unmapped or unbound entity names" = 0) |
| 4 | Model Assurance page / `Source_Health` table | The 7 entity-master rows read **OK** with their row counts (20, 12, 1980, 4, 4, 99, 12) |
| 5 | Executive Overview | Week 39 selected by default; figures unchanged from V3.3 (474,903 records, 39 weeks) |

## 4. If the refresh stops with a `PDC.EntityMaster` error
V3.3.1 deliberately stops instead of loading fallback names. The message names the file and the reason:

| Message contains | Cause | Action |
|---|---|---|
| `Entity master file not found: ...\master\<file>` (and shows the current `pDataRoot`) | `pDataRoot` does not point at `02_Data_V3.2`, or archive `V3.3_02_Data_Master_and_W39.zip` was not extracted into the same folder | Correct `pDataRoot` (step 2.2), or re-extract archive 02 into `C:\PDC` |
| `required column(s) missing` | Master file edited / saved by Excel with changed headers | Restore the file from archive 02 |
| `contains no data rows` | Master file emptied | Restore the file from archive 02 |
| `duplicate key(s)` | The same ID appears twice in the master | Remove the duplicate row (owner decision), or restore the file |
| `being used by another process` / access denied | The CSV is open in Excel or the folder is not readable | Close Excel / fix folder permissions, refresh |
| `Formula.Firewall` / privacy | Privacy levels not set | Step 2.3 (Organizational) |

## 5. Rollback to V3.3
1. Close Power BI Desktop.
2. Copy the folder `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\V3.3.1_Hotfix\ROLLBACK_V3.3_original_files\01_PowerBI_Project`
   onto `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\` and choose **Replace**. This restores the 3 original V3.3 files
   byte for byte; their SHA-256 values are in `HOTFIX_MANIFEST.json`.
   Alternative: re-extract `V3.3_01_PowerBI_Project.zip` with *Replace*.
3. Optional: delete the `V3.3.1_Hotfix` folder. It is not used by the report.
4. Open the `.pbip` and refresh.
