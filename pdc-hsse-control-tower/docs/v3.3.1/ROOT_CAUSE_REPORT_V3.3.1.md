# V3.3.1 - Root cause report: "CNS-01 - not in entity master" in Power BI Desktop

| Item | Value |
|---|---|
| Defect | Consultant slicer (and every consultant label) shows `CNS-01 - not in entity master`, `CNS-02 - not in entity master`, ... instead of the governed names |
| Severity | Release-blocking (all entity display names depend on the same loading mechanism) |
| Reported on | V3.3 package (10 download archives) opened in Power BI Desktop by the owner |
| Fixed in | V3.3.1 hotfix - Power Query only (3 files of the semantic model definition) |
| Power BI Desktop execution of the fix | **NOT performed** in this environment (no Windows / Power BI Desktop). The query logic was traced and replicated in Python; see section 6 |

## 1. Trace of the execution chain

| Step | Object | Finding |
|---|---|---|
| 1 | `pDataRoot` -> `DataRoot` | Trims quotes, spaces and a trailing `\`; errors if empty. Facts load in the owner's Desktop (the slicer lists CNS-01..CNS-20), so `DataRoot` evaluated to a folder that contains `source\Consultants` |
| 2 | `FolderPath_EntityMaster` = `DataRoot & "\master"`; `FilePath_*_Master` = folder & file name | Same derivation as the fact path. Paths are correct for the distributed layout `02_Data_V3.2\master\*.csv` |
| 3 | Distributed master files (`V3.3_02_Data_Master_and_W39.zip`) | All 7 present after reassembly; parsed with UTF-8 / comma / quoted CSV: consultants 20 rows, contractors 12, contractor source map 12, departments 4, operation areas 4, project catalogue 1,980, projects 99. Correct headers, CRLF, 0 duplicate keys. `projects_master.csv` has a UTF-8 BOM (harmless) |
| 4 | Keys | Exports carry `Consultant_ID` = `CNS-01`..`CNS-20`; master `Consultant_ID` = `CNS-01`..`CNS-20`. Both sides are trimmed and upper-cased before the join. 20/20 match (Python replica) |
| 5 | Loaders `Entity_Consultants_Raw` ... `Entity_Projects_Raw` (V3.3) | Each loader was `try (Csv.Document(File.Contents(FilePath_X)) ...) otherwise Empty`. **Any error while reading the master - file not at the expected place, file locked by another program, data-source permission / privacy evaluation error, unreadable content - was converted into an EMPTY table, and the error message was discarded** |
| 6 | `DimConsultant`, `FactData_Normalized` | Left join of the export IDs to `Entity_Consultants_Raw`; no match -> `[Consultant_ID] & " - not in entity master"`. With an empty master every ID gets exactly the text seen in Desktop |
| 7 | `DimProject` / `fnNormalizeContractors` / `fnNormalizeDepartments` | Same pattern ("Unbound project ...", "CTR-xx - not in entity master", department / area codes shown instead of names) |
| 8 | Data sources | Facts were read through `Folder.Files(<root>\source\Consultants)` (a FOLDER data source); each master through `File.Contents(<root>\master\x.csv)` (seven separate FILE data sources). DimConsultant / DimProject / FactData_Normalized combine the two kinds of sources, so the masters depended on their own data-source permission and privacy evaluation, separate from the facts |
| 9 | DAX / visuals | Display only. The slicer shows `DimConsultant[Consultant_Name]`; no visual, measure or relationship produces or changes the fallback text |

## 2. Root cause

**The defect is in the Power Query master-loading mechanism, not in the data and not in the visuals.**

1. **Silent error masking (primary defect).** All seven entity-master loaders wrapped the read in `try ... otherwise Empty`.
   When the master read failed at runtime in Power BI Desktop, the loader returned an empty table without any error, the
   joins found no master row, and the model loaded successfully with fallback labels (`CNS-01 - not in entity master`).
   The refresh showed no error, so the real cause was hidden from the user. Static QA could not detect it, because it
   validated the CSV files and the M text, and never ran the Desktop data-source layer.
2. **Masters read through a different data source than the facts (contributing defect).** The facts used a folder data
   source and the masters seven file data sources. A master read can therefore fail while the facts succeed - this is
   exactly the observed pattern (IDs present, names missing). Examples are: a different permission / privacy entry for
   the master files in *Data source settings*, a master file locked because it is open in Excel, or `pDataRoot`
   pointing to a data folder of an earlier version that has `source\Consultants` but no `master` folder.
3. **Documentation gap.** The V2.4.1 setup guide described the privacy-level setting and the `master` folder requirement,
   but the V3.3 `START_HERE` / setup guide did not.

**What cannot be determined from here:** the exact error that Desktop raised on the owner's machine. The V3.3 loaders
threw that message away, and Desktop was not run in this environment. Every possible trigger produces the same symptom
through the same silent `try`. V3.3.1 removes the masking, so if any of those triggers is still present the refresh
now stops and **names the file and the reason**. It does not show fallback names.

**What was ruled out:**
- missing files in the release;
- wrong file names or headers;
- delimiter or encoding problems;
- BOM, case and whitespace in keys;
- duplicate keys;
- a key-type mismatch;
- a mismatch between the repository master and the V3.2 package master (byte-identical);
- defects in the join logic;
- DAX or visual involvement.

## 3. Correction (narrow, Power Query only)

| # | Change | File |
|---|---|---|
| 1 | New function `fnReadEntityMaster(fileName, requiredColumns, allowEmpty)`. It reads `<pDataRoot>\master\<file>` through `Folder.Files(DataRoot)`, **the same data source as the consultant exports**. It strips a UTF-8 BOM and spaces from the header names. It raises an explicit `PDC.EntityMaster` error when the file is not found (with the current `pDataRoot` in the message), when a required column is missing, or when the file has no rows | `expressions.tmdl` |
| 2 | New function `fnRequireUniqueKeys`. A duplicate master key raises an error; before, duplicates were dropped silently by `Table.Distinct` | `expressions.tmdl` |
| 3 | The 7 `Entity_*_Raw` loaders call the two functions. `try ... otherwise Empty` is removed. Columns, cleaning and keys are unchanged | `expressions.tmdl` |
| 4 | `FactData_Raw` lists files with `Folder.Files(DataRoot)`, filtered to `<DataRoot>\source\Consultants\` - **exactly the same 40 export files** (20 W39 + 20 history). Facts and masters now come from ONE data source | `expressions.tmdl` |
| 5 | New diagnostic query `Entity_Resolution_Gate` (not loaded): one row per entity type with expected / resolved / unresolved / fallback counts and PASS/FAIL | `expressions.tmdl` |
| 6 | `Source_Health` master rows run the model's own loader (`fnReadEntityMaster`) and show its exact error message | `tables/Source_Health.tmdl` |
| 7 | Query order annotation lists the 3 new queries | `model.tmdl` |

**Kept unchanged:**
- the governed master files (still the single source of truth);
- the names themselves;
- the fallback texts in DimConsultant / FactData_Normalized / fnNormalizeContractors, so a genuinely unknown ID in future data is still reported, never hidden;
- `Entity_Normalization_Check` and `Entity_Master_Review`;
- every table column, measure, relationship, visual, page, bookmark and theme;
- all data files.

Not done (prohibited or not needed):
- no labels renamed in visuals;
- no hard-coded names;
- no DAX mapping;
- no suppressed fallback;
- no removed checks;
- no `fastCombine` / privacy bypass.

## 4. Why this resolves the runtime defect (and not only the symptom)

- **Data-source split.** The data-source-dependent failure path is removed: masters and facts are one folder data source.
  If the facts can be read, the masters are read through the same access path and permissions.
- **No silent empty table.** A master that genuinely cannot be read no longer produces a "successful" refresh with
  fallback names. The refresh stops with a message such as
  `Entity master file not found: C:\...\master\consultants_master.csv - pDataRoot must be the folder that contains 'master', 'source' and 'documentation' (current pDataRoot: ...)`.
- **Visible gate.** Unresolved IDs that are not caused by a read failure (an ID missing from the master) still appear in
  the data with the explicit fallback text, and the `Entity_Resolution_Gate` query shows FAIL with the list of keys.

## 5. Files changed

See `CHANGED_FILES_V3.3.1.md` (SHA-256 before / after). Only 3 files of `01_PowerBI_Project` change. No report file and no
data file changes.

## 6. Verification performed (and not performed)

| Verification | Result |
|---|---|
| Python replica of the resolution chain on the distributed `02_Data_V3.2` | 20/20 consultants, 99/99 projects, 12/12 contractors, 4/4 departments, 4/4 operation areas resolved; **0 unmatched**; 0 fallback names; 474,903 records; 39 weeks |
| BEFORE (V3.3 semantics, master read failing) | 20/20 consultants show `CNS-xx - not in entity master`, which reproduces the Desktop symptom |
| AFTER (V3.3.1 semantics, master read failing) | refresh stops with a `PDC.EntityMaster` error; no fallback names |
| Negative controls (missing file, renamed header, duplicate key, header-only file, removed contractor, unknown ID, missing department, wrong pDataRoot) | all detected (FAIL as expected); BOM / padded headers tolerated |
| Static M lint, TMDL semantic check, PBIR schema validation | PASS |
| V3.3 visual QA (G1-G8 + 7 negative controls); geometry / formatting / binding fingerprints | PASS; fingerprints identical to V3.3 |
| **Power BI Desktop refresh with the hotfix** | **NOT PERFORMED** - pending owner verification (checklist in `INSTALL_REFRESH_ROLLBACK_V3.3.1.md`) |
