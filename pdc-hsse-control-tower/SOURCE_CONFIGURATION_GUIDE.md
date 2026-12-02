# SOURCE_CONFIGURATION_GUIDE — governed entity master (V2.4.1)

Every entity display name the dashboard shows is read from one governed folder: the consultants, contractors, projects, departments and Operation Area names. The dashboard itself contains no names: change a name in the master file, refresh, and every page follows.

## 1. Where the model reads from

`pDataRoot` (the only parameter) → `DataRoot` → `FolderPath_EntityMaster` = **`<pDataRoot>\master\`**.

The default is `C:\PDC_HSSE\Data\master`. There is no other path in the model and no machine-specific path. If you move the data, change `pDataRoot` only.

| File in `<pDataRoot>\master\` | Status | Power Query reader | Key | Feeds (model fields) |
|---|---|---|---|---|
| `consultants_master.csv` | **Required** | `Entity_Consultants_Raw` | `Consultant_ID` | `DimConsultant[Consultant_Name]`, `Consultant_Display_Name`, `Consultant_Short_Name`, `Consultant_Company`; `FactKPI[Consultant_Name]` |
| `contractors_master.csv` | **Required** | `Entity_Contractors_Raw` | `Contractor_ID` | `DimProject[Contractor_Name]` (= display name), `Contractor_Full_Name`, `Contractor_Short_Name`, `Contractor_ID`; `FactKPI[Contractor_Name]`, `FactKPI[Contractor_ID]` |
| `project_name_catalogue.csv` | **Required** | `Entity_ProjectCatalogue_Raw` | Area + Department + `Slot` | `DimProject[Project_Name]`, `Project_Short_Name`, `Site_Location`, `Project_Type`, `Voltage_Level`; `FactKPI[Project_Name]` |
| `departments_master.csv` | **Required** | `Entity_Departments_Raw` | `Department_Code` | `DimProject[Department]`, `Department_Short_Name`; `FactKPI[Department]`. The code stays in `Department_Code` |
| `operation_areas_master.csv` | **Required** | `Entity_OperationAreas_Raw` | `Operation_Area_Code` | `DimProject[Operation_Area_Name]`. Codes stay on every visual |
| `projects_master.csv` | Optional | `Entity_Projects_Raw` | `Contract_No` | Frozen project bindings, which take precedence over the catalogue. Ships header-only |
| `contractor_source_map.csv` | Optional | `Entity_ContractorSourceMap_Raw` | exported contractor name | Exported name → `Contractor_ID` |
| `entity_master.csv`, `entity_master.json` | Informational | — (not read) | — | Consolidated export of the release's master, for review and audit |

The real-company contractor reference list is kept **outside** the data folder, in `Docs\entity_master\contractors_reference_list.csv`. It is marked `NOT ASSIGNED`, and no query reads it.

### What happens when a file is missing

Every reader is defensive.

- A missing or unreadable file gives an empty table, never a refresh error.
- The affected names then show an explicit state instead of a placeholder:
  - `CNS-07 - not in entity master`
  - `Unbound project <Contract_No>`
  - `Unmapped contractor - see Entity_Master_Review`
- `Source_Health` shows the file as `MISSING`, and its Detail column says: *copy the 'master' folder from the release into pDataRoot*.

## 2. Governance rules

1. **Names live only in `Data\master`.** Never type a name into a visual, a slicer, a filter or a measure.
2. **Keys never change.** Keep `Consultant_ID`, `Contractor_ID`, `Contract_No`, `Department_Code` and `Operation_Area_Code` as exported. Relationships and assignments depend on them.
3. **Names are unique** within their file. The release gate (`Tools\entity_master.py --check`) rejects duplicates.
4. **Consultants are individual persons.** The CNS-01…CNS-20 names are the owner-approved, illustrative display mapping. They are not verified personnel records: `Identity_Verification_Status` = *Not verified - illustrative name*.
5. **`Consultant_Company` stays blank** until an authoritative employer mapping is supplied. It is never inferred.
6. **Contractors stay fictional while the performance data is synthetic.**
   - The display names end in `(fictional)`.
   - Real company names may replace them only when two things are both true: an authoritative contractor-to-contract assignment exists, and the performance data is real. Until then, synthetic adverse HSSE results must not be attributed to an identifiable company.
7. **Project names are illustrative.** They are not awarded contracts, and their voltage or type is a naming convention, not a specification.
8. **Provenance stays visible.** `Demo_Flag` and the DEMO / SYNTHETIC banner text are not entity names and are kept.

## 3. Common tasks

| Task | How |
|---|---|
| **First use** | Extract the ZIP to `C:\`. `Data\master` is already in place. Refresh. |
| **`pDataRoot` points to your own folder (Option B)** | Copy `C:\PDC_HSSE\Data\master` into that folder, next to `source` and `documentation`. |
| **Freeze the 99 project names** (recommended, once) | Follow `FULL_PROJECT_MASTER.md` → *Freeze the 99 names*. The query `Entity_Project_Master` → Copy Entire Table → Excel, with cells set to Text → save as CSV UTF-8 → `projects_master.csv`. |
| **Rename one project** | After freezing, edit its row in `projects_master.csv` and refresh. |
| **Map a new exported contractor name** | Add `Source_Contractor_Name,Contractor_ID` to `contractor_source_map.csv`. Exported names `Demo Contractor A…L` are already mapped to CTR-01…12. |
| **Add an authoritative consultant employer** | Fill `Consultant_Company` in `consultants_master.csv` from the authoritative source only. Record the source in your change log. The V2.4.1 gate expects blanks, so this is a new governed change. |
| **Add a department code** | Add a row to `departments_master.csv`. Its projects use the area's `*` catalogue group until a catalogue group is added (`Tools\entity_master.py`). |
| **Change an approved name** (consultant, department, area) | This needs owner approval: the V2.4.1 release gate verifies the locked mapping. Edit the CSV, refresh, and record the approval. |

Edit CSV files in Excel with all cells formatted as **Text**, then save as **CSV UTF-8 (Comma delimited)**. Keep the header row exactly as it is: the readers select columns by name, so extra columns are ignored and a missing column is reported. Notepad also works.

## 4. Check after any change (two minutes)

1. **Home → Transform data → `Source_Health`.** Every Required row must be `OK`. Rows 6 and 9–12 are the entity master.
2. **`Entity_Master_Review`.** Every entity must read `MAPPED`. Investigate any `UNMAPPED`, `COLLISION` (two exported names on one Contractor_ID) or `PLACEHOLDER_REMAINING`.
3. **`Entity_Normalization_Check`.** All 16 rows must read `PASS`: rows, values, checksums, keys, 1:1 names, and a row-level fingerprint.
4. **Close & Apply → Refresh.**

`Entity_Master_Review` and `Entity_Normalization_Check` are diagnostic queries. They are *not loaded*, so they add nothing to the model's size or refresh.

## 5. Developer tools (optional, need Python)

| Command | Effect |
|---|---|
| `python Tools\entity_master.py --check Data\master` | Validates the files on disk and fails on any problem: the locked consultant mapping, fictional contractors, unique names, catalogue capacity, placeholder words, and real-company names appearing in a master file. |
| `python Tools\entity_master.py` | Regenerates every master file from the tool's definitions, into the repository's `entity_master\` folder. It never overwrites `projects_master.csv`. **Do not run it after manual CSV edits** unless you first copy those edits into the tool. |

## 6. Relationship to the source exports

The consultant exports (`Data_Export.csv`) are **not modified**: their names are read, then replaced only in memory by Power Query. The as-exported names are kept in hidden audit columns: `Consultant_Name_Source`, `Project_Name_Source` and `Contractor_Name_Source`. Deleting or editing the master can never damage a source file.
