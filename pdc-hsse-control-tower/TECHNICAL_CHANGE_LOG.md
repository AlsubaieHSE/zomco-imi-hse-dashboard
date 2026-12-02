# TECHNICAL_CHANGE_LOG: V2.4.1 Entity Master Normalization

**Base:** V2.4 Executive Design Perfection, commit `e61317a`. **Full history:** `docs/02_Technical_Change_Log.md`.
**Objective (one):** replace placeholder entity labels with governed names at the data / semantic-model level. The dashboard design is not changed.

## Result in one table

| Area | Change |
|---|---|
| Visual geometry, all 7 pages and 269 visuals | **None.** Fingerprint identical: x, y, width, height, z, tab order, type and page canvas |
| Report files (281) | **1 authorised change:** a stale saved slicer selection on a placeholder project was removed (below) |
| Measures (177, including the 58 originals) | **None.** Hash-identical |
| Relationships (16) | **None** |
| Existing columns | **None** removed or retyped. Every pre-existing column block is byte-identical |
| Power Query | 20 queries added; 1 removed (`Consultant_Master_Raw`, replaced by `Entity_Consultants_Raw`); 1 path repointed |
| Columns | 26 added (DimProject +17, DimConsultant +4, FactKPI +5). 11 of them are hidden audit and provenance columns |
| Packaging | `Data\master\` added. `cache.abf` no longer shipped. The reference list goes to Docs only |

## Report: one file, one object

| File | Change | Reason |
|---|---|---|
| `pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json` (Project & Contractor Performance → project slicer) | Removed `visual.objects.general`, the saved In-filter `DimProject[Project_Name] = 'EOA Demo Project 02-05'` (47 lines). The JSON was rewritten byte-exactly; nothing else changed. | The value no longer exists after normalization, so the saved selection would blank the page. The slicer now opens on all projects. The selection had been present since v2.1. Earlier inventories missed it because they truncated the filter JSON. |

No visual was resized, moved, restyled or rebound. Header texts still read "Release V2.4": changing them would be a visual-text change, and this release forbids that. You can identify V2.4.1 by the `Data\master` folder, the `Entity_*` queries and the governed names after refresh.

## Semantic model

### Power Query (`expressions.tmdl`)

| Query | Change |
|---|---|
| `FolderPath_EntityMaster` | **New.** `DataRoot & "\master"`, derived from `pDataRoot` |
| `FilePath_Consultant_Master` | **Repointed** to `<pDataRoot>\master\consultants_master.csv` (was the optional `source\Master\Consultant_Master.csv`). Lineage tag kept |
| `FilePath_Contractor_Master`, `FilePath_Contractor_Source_Map`, `FilePath_Project_Catalogue`, `FilePath_Project_Master`, `FilePath_Department_Master`, `FilePath_Operation_Area_Master` | **New** paths, all under `FolderPath_EntityMaster` |
| `Consultant_Master_Raw` | **Removed.** Replaced by `Entity_Consultants_Raw` |
| `Entity_Consultants_Raw`, `Entity_Contractors_Raw`, `Entity_ContractorSourceMap_Raw`, `Entity_Departments_Raw`, `Entity_OperationAreas_Raw`, `Entity_ProjectCatalogue_Raw`, `Entity_Projects_Raw` | **New** master readers. They select columns by name (`MissingField.UseNull`), trim text, de-duplicate on the key, and buffer. A missing or unreadable file gives an **empty table, never a refresh error**. |
| `fnNormalizeContractors` | **New.** Contractor_ID precedence: an export column `Contractor_ID` (kept as is) → `contractor_source_map.csv` → suffix rule (`… A` → CTR-01, `… 07` → CTR-07). Display names come from `contractors_master.csv` |
| `fnNormalizeDepartments` | **New.** Label taken from `departments_master.csv` by code. An unknown code keeps the code as its label and is reported |
| `FactData_Normalized` | **New.** `FactData_Raw` with governed display names. It renames Consultant_Name, Project_Name, Contractor_Name and Department to `*_Source` / `Department_Code`, then adds the governed columns. All joins are left joins on unique keys. Project names come from `DimProject`, so a fact row and its dimension always agree |
| `Entity_Project_Master`, `Entity_Master_Review`, `Entity_Normalization_Check` | **New diagnostics, not loaded:** the 99-row project master to freeze, the per-entity review, and the 16-row reconciliation |

Firewall-safe pattern, as in V2.3: readers reference only text path queries, and combining queries reference only other queries. Refresh reads the 7 small master CSVs in addition to the existing sources.

### Tables

| Table | Change |
|---|---|
| `DimConsultant` | Partition rebuilt on `consultants_master.csv` by `Consultant_ID`. The 7 existing columns are kept with their lineage tags. **+4:** `Consultant_Display_Name`, `Consultant_Short_Name`, `Consultant_Name_Source` (hidden) and `Entity_Source_Type` (hidden). `Master_Name_Check` adds `REPLACED_PLACEHOLDER`. `Consultant_Company` comes only from the master and is blank: no employer is inferred. |
| `DimProject` | Partition rebuilt. Contract grain and the area and department assignments come from the export, unchanged. Project names follow the rule *frozen file → catalogue slot by Contract_No rank within Operation Area × Department*, plus contractor, department and area normalization. The 9 existing columns are kept. **+17:** `Department_Code`, `Department_Short_Name`, `Operation_Area_Name`, `Contractor_ID`, `Contractor_Full_Name`, `Contractor_Short_Name`, `Project_Short_Name`, `Site_Location`, `Project_Type`, `Voltage_Level`, `Project_Status`; hidden: `Contractor_Entity_Source_Type`, `Contractor_Binding_Method`, `Project_Entity_Source_Type`, `Project_Binding_Method`, `Project_Name_Source`, `Contractor_Name_Source`. |
| `FactKPI` | One line: `Source = FactData_Raw` → `Source = FactData_Normalized`. Every later step is unchanged. **+5:** `Department_Code`, `Contractor_ID`; hidden: `Consultant_Name_Source`, `Project_Name_Source`, `Contractor_Name_Source` |
| `Source_Health` | Row 6 is now *Entity master - consultants (persons)*, Required. Rows 9–12 are Required: contractors, project catalogue, departments, operation areas. Rows 13–14 are optional: frozen bindings and the contractor source map. Regenerated by `tools/build_source_health.py` |
| `model.tmdl` | Query-order annotation only |
| Unchanged | Every other table, including `DimOperationArea` (a calculated table of area codes), `pDataRoot`, `DataRoot`, all measures and all relationships |

### What the existing fields show after refresh

| Field (binding unchanged) | Before | After |
|---|---|---|
| `DimConsultant[Consultant_Name]`, `FactKPI[Consultant_Name]` | Demo Consultant 01 … 20 | Owner-approved person names (CNS-01 Faisal Ahmed Al-Qahtani …) |
| `DimProject[Contractor_Name]`, `FactKPI[Contractor_Name]` | Demo Contractor A … L | Fictional names, e.g. *Arvanta Power Contracting (fictional)* |
| `DimProject[Project_Name]`, `FactKPI[Project_Name]` | COA Demo Project 01-04 … | Illustrative power-sector names, e.g. *Riyadh North 380 kV Bulk Supply Point* |
| `DimProject[Department]`, `FactKPI[Department]` | Generals / REN / REI / Thermal | General & New Business / Renewable Energy / Renewable Energy Interconnection / Thermal |
| `Operating_Area` | COA / EOA / SOA / WOA | Unchanged. The full name is in `DimProject[Operation_Area_Name]` |

## Governed entity master (new)

`Data\master\` holds `consultants_master.csv`, `contractors_master.csv`, `project_name_catalogue.csv` (1,980 unique names = 4 areas × 5 groups × 99 slots), `departments_master.csv`, `operation_areas_master.csv`, `projects_master.csv` (header-only until frozen), `contractor_source_map.csv`, and the consolidated `entity_master.csv` / `entity_master.json`. The real-company reference list is in `Docs\entity_master\contractors_reference_list.csv`: NOT ASSIGNED, never read, and blocked from every master file by the release gate.

## Packaging

* ZIP: `PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization.zip`, with the single top folder `PDC_HSSE`.
* **`cache.abf` is not shipped.** It held the placeholder names. The report opens empty until the first refresh, so refresh is mandatory.
* New top-level documents:
  - `ENTITY_MAPPING_BEFORE_AFTER.md` / `.csv`
  - `FULL_PROJECT_MASTER.md`
  - `VISUAL_GEOMETRY_REGRESSION_REPORT.md`
  - `DATA_INTEGRITY_RECONCILIATION_REPORT.md`
  - `SOURCE_CONFIGURATION_GUIDE.md`
* Updated: `README_SETUP.md`, `Data\README_DATA.md`, `SOURCE_MANIFEST.md`, `QA_REPORT.md`, `CONSULTANT_PAGE_PROTECTION_REPORT.md`, `POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md`.

## Tools

| Tool | Status | Purpose |
|---|---|---|
| `tools/entity_master.py` | new | Generates the governed master and validates it. `--check <folder>` is the release gate: locked consultant mapping, fictional contractors, uniqueness, catalogue capacity, placeholder words, no reference-list company in any master file |
| `tools/apply_entity_model.py` | new | Applies every model change above in one idempotent step (refuses to run twice) |
| `tools/qa/release_fingerprint.py` | new | Records the before-state and compares the after-state: geometry on all pages, report-file hashes, measures, relationships, columns |
| `tools/qa/m_lint.py` | new | Power Query parser and identifier resolver. Negative controls: a missing comma, an unknown step and a bracket mismatch are all caught. Written in-house because installing the Microsoft parser package was refused by this environment's policy |
| `tools/build_v241_docs.py` | new | Mapping, regression and project-master documents from the master and the PBIP |
| `tools/build_release.py` | updated | V2.4.1 name. Packages `Data\master` and drops the cache. Release gate adds the fingerprint, M lint, frozen-page dependency check and entity master check. The ZIP check also verifies the master files are present and `cache.abf` is absent |
| `tools/qa/protection_check.py` | updated | Frozen-page dependency check. Authorised tables may change **additively only**: every existing column block must be byte-identical. Only the listed entity queries may differ. Negative control: altering an existing column or an unrelated query fails it |
| `tools/qa/visual_audit.py` | updated | Worst-case entity texts are read from the master (the longest governed name) |
| `tools/build_source_health.py` | updated | Entity-master rows |

## Static results

| Check | Result |
|---|---|
| Before/after fingerprint | PASS: geometry identical on 7 pages; 1 authorised report file; measures, relationships and columns unchanged |
| Consultant release gate (frozen page) | PASS: 0 issues |
| Frozen-page dependency check | PASS: authorised additive changes only |
| M lint | PASS: 41 queries, 0 findings |
| Schema / references / portability | PASS / PASS / PASS |
| Entity master check | PASS |
| Text-fit audit (editable pages) | 0 predicted truncations. The longest project name, 60 characters, fits the project card: ~483 of 604 px |

## Not tested (needs Power BI Desktop and the source exports)

Refresh; `Entity_Normalization_Check` (16 rows); `Entity_Master_Review`; rendered text of the 22 entity-name visuals; and the frozen profile card. See the owner decision in `VISUAL_GEOMETRY_REGRESSION_REPORT.md`.

## Known limitations

1. **The exact 99 project bindings are created at the first refresh.** Contract_No values exist only in the exports, which were not supplied. Freeze them once (`FULL_PROJECT_MASTER.md`).
2. **Frozen Consultant page, profile card (184 px, 13 pt):** the governed names (20–28 characters) are predicted to be cut, where the 18-character placeholder fitted. Nothing was changed, because the page is frozen. The options are listed for your decision.
3. Narrow visuals (three 308 px bar charts, the 140–246 px slicers) will shorten long names with an ellipsis. Short-name fields now exist if you approve a follow-up rebind.
4. `Project Consultant Display` concatenates consultant names when a contract has more than one, which can exceed the card.
5. Department codes outside Generals / REN / REI / Thermal keep the code as their label and use the `*` catalogue group. An Operation Area outside COA / EOA / SOA / WOA gives `Unbound project …`. Both are reported.
6. When freezing via Excel, format the cells as Text first, or Excel may alter the Contract_No values.
