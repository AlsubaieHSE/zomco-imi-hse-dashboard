# README_SETUP — PDC HSSE Control Tower (portable release, V2.4.1 Entity Normalization)

**Goal:** Download → transfer via Teams → extract → open the PBIP → set one parameter (`pDataRoot`) → refresh → use the dashboard.

You never edit Power Query scripts. Every source path in the model is built from the single parameter **`pDataRoot`**.

---

## 0. What is in the ZIP

```
PDC_HSSE\
├─ README_SETUP.md          ← this file
├─ SOURCE_MANIFEST.md       ← every source file, its expected location, included or missing
├─ QA_REPORT.md             ← what was verified, and what still needs your Desktop test
├─ Project\
│   ├─ PDC KPI Dashboard.pbip        ← open this
│   ├─ PDC_KPI_Dashboard.Report\
│   └─ PDC_KPI_Dashboard.SemanticModel\
├─ Data\                    ← = pDataRoot (default C:\PDC_HSSE\Data)
│   ├─ README_DATA.md
│   ├─ master\              ← governed ENTITY MASTER (display names) - included, read by the model
│   ├─ source\              ← KPI master workbook; Consultants\ with each consultant's Data_Export.csv
│   └─ documentation\       ← KPI governance change log
├─ Docs\                    ← technical, executive and Arabic documentation
└─ Tools\                   ← static QA scripts (optional, need Python)
```

## 1. Download and transfer (iPad → laptop)

1. On the iPad, download the ZIP and send it to yourself in Microsoft Teams (chat or Files).
2. On the work laptop, download it from Teams. It lands in `Downloads`.
3. **Unblock the ZIP** before extracting. Right-click the ZIP → **Properties** → tick **Unblock** (if shown) → **OK**. This stops Windows from tagging every extracted file as "from the internet".

## 2. Extract to a short path (recommended: `C:\`)

1. Right-click the ZIP → **Extract All…**
2. Change the destination to **`C:\`** → **Extract**. You get `C:\PDC_HSSE\…`.

**Why `C:\`:**
- `pDataRoot` already defaults to `C:\PDC_HSSE\Data`, so no parameter change is needed.
- A short path keeps PBIP files well inside the Windows 260-character path limit.

**If you cannot write to `C:\`**, extract anywhere short, for example `C:\Users\<you>\PDC_HSSE`. Then set `pDataRoot` in step 4. Avoid deep OneDrive or Downloads sub-folders.

## 3. Put the source files in place

The source files are **not included** in this release (see `SOURCE_MANIFEST.md`). Use **one** of these options.

* **Option A — copy files into the package.** Copy your source files into `C:\PDC_HSSE\Data\`, keeping this structure:
  ```
  Data\source\PDC_KPI_Dashboard_DEMO.xlsx
  Data\source\Consultants\<one folder per consultant>\Data_Export.csv
  Data\documentation\KPI_Direction_Change_Log.xlsx
  ```
  Your existing project folder (`…\PDC_KPI_Project_Step1\`) already has exactly this layout. Copy its `source` and `documentation` folders into `Data\`.

* **Option B — point at your existing folder.** Leave the files where they are and set `pDataRoot` to the folder that **contains** `source` and `documentation` (for example `C:\Users\<you>\Downloads\PDC_KPI_Project_Step1`).
  **Also copy the `master` folder** from `C:\PDC_HSSE\Data\master` into that folder, next to `source` and `documentation`. The model reads every entity display name (consultants, contractors, projects, departments, areas) from `<pDataRoot>\master\` (see `SOURCE_CONFIGURATION_GUIDE.md`).

The `Data\master` folder is **already in place** for Option A. It holds display names only, no performance data.

## 4. Open the project and set `pDataRoot`

1. Open `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` (double-click, or Power BI Desktop → **File → Open report → Browse**).
   * Use the same or a newer Power BI Desktop version than the one that produced v2.1. The project uses the PBIR report format and the TMDL model format.
   * If Desktop says the format is not supported, go to **File → Options and settings → Options → Preview features**. Enable *Power BI Project (.pbip) save option*, *Store semantic model using TMDL format* and *Store reports using enhanced metadata format (PBIR)*. Restart Desktop and open again.
2. **Home → Transform data (small arrow ▾) → Edit parameters.**
3. In **pDataRoot**, type the folder that contains `source` and `documentation`:
   * Option A: `C:\PDC_HSSE\Data` (the default; leave it as is)
   * Option B: your existing folder

   Quotes, surrounding spaces and a trailing `\` are tolerated, so "Copy as path" from Explorer works.
4. Click **OK**. If a yellow bar says *There are pending changes in your queries that haven't been applied*, click **Apply changes**.

## 5. Check the sources BEFORE refreshing (30 seconds)

1. **Home → Transform data** (opens the Power Query Editor).
2. In the **Queries** pane, click **Source_Health**.
3. Every row with **Requirement = Required** must show **Status = OK**. Read the **Detail** column for anything else:

| Status | Meaning | Fix |
|---|---|---|
| `MISSING` | File or folder not found at *Expected_Location* | Fix `pDataRoot`, or copy the file to that location |
| `SCHEMA_ERROR` | File found, but a sheet or column that refresh needs is missing (named in *Detail*) | Use the correct workbook version; do not rename sheets or columns |
| `NOT PROVIDED` (Optional) | Optional governed source is absent | Nothing to do. The page shows "Source Not Connected" |

The five **Entity master** rows (consultants, contractors, project name catalogue, departments, operation areas) are **Required**: if they show `MISSING`, the `master` folder is not under `pDataRoot` (step 3).

4. **Close & Apply.**

## 6. Refresh (mandatory - the release ships without saved data)

The release does **not** include the old data cache (it held the placeholder names), so every page is **empty until you refresh**.

1. **Home → Refresh**.
2. If Desktop asks *"Information is required about data privacy"*:
   * Set every source to **Organizational** → **Save**.
   * Alternatively: **File → Options and settings → Options → Current file → Privacy → Ignore the privacy levels…**. Use this only if your organisation's policy allows it.
3. If Desktop asks for credentials for local files, choose **Windows → Use my current credentials → Connect**.

## 7. Confirm the result

1. Open the **Model Assurance** page. It is hidden in reading view, but authors can see it in Desktop.
2. Section **E · Source Health** must show **Required sources not OK = 0**.
3. Section **D** shows the entity counts: consultants, projects, contractors and conflicts.
4. Open **Consultant Performance Intelligence**, pick a consultant, then right-click a project → **Drill through → Project & Contractor Performance**.
5. Follow the acceptance script in `Docs\04_QA_Report.md` if you want a full test.
6. **V2.4.1 entity check:** Home → Transform data → in the Queries pane open **Entity_Normalization_Check** (every row must read `PASS`) and **Entity_Master_Review** (no `UNMAPPED`, `COLLISION` or `PLACEHOLDER_REMAINING`). Details: `DATA_INTEGRITY_RECONCILIATION_REPORT.md`.
7. **Freeze the project names (recommended, once):** open **Entity_Project_Master**, copy the table and save it as `<pDataRoot>\master\projects_master.csv` (steps in `FULL_PROJECT_MASTER.md`).

## 8. If something fails, send these back to Claude Code

* A screenshot of the error dialog. Click **Show details** and capture the full text.
* A screenshot of the **Source_Health** query preview from step 5.
* Your Power BI Desktop version: **Help → About**.

## Troubleshooting

| Error text (Desktop) | Likely cause | Fix |
|---|---|---|
| `DataSource.NotFound: File or Folder: We couldn't find …` | `pDataRoot` points to the wrong folder | Step 4; check Source_Health |
| `PDC.Config: pDataRoot is empty` | The parameter was cleared | Step 4 |
| `Expression.Error: The key didn't match any rows in the table` | A sheet name differs (for example *01 KPI Master*) | Source_Health → *Detail* lists the sheets found |
| `Expression.Error: The column 'X' of the table wasn't found` | A workbook or CSV column was renamed or removed | Source_Health → *Detail* names the column |
| `Formula.Firewall: … rebuild this data combination` | Privacy levels are not set on this machine | Step 6.2 |
| Path too long / file not found while opening the PBIP | Extracted too deep | Re-extract to `C:\` (step 2) |
| Pages are empty after opening | Expected: V2.4.1 ships without saved data | Refresh (step 6) |
| Names read `CNS-01 - not in entity master`, `Unbound project …` or `Unmapped contractor …` | The entity master files are not under `<pDataRoot>\master\` | Step 3 (Option B: copy the `master` folder); check Source_Health |

## Limitation: why one parameter is still needed

Power BI Desktop and Power Query cannot discover the folder a `.pbip` was opened from. There is no M function that returns the project's own location. So paths cannot be made relative to the PBIP automatically.

The simplest reliable native method is therefore:
1. one text parameter (`pDataRoot`),
2. a default that works when you extract to `C:\`,
3. a `Source_Health` query that tells you exactly what is wrong before you refresh.
