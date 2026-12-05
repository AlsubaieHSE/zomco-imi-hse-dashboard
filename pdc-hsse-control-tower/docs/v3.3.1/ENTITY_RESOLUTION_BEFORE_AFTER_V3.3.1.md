# V3.3.1 - Entity resolution BEFORE / AFTER

Python replica of the Power Query resolution chain, run on the distributed `02_Data_V3.2` data root. **Not a Power BI Desktop execution.**

## 1. BEFORE - V3.3 loader semantics when the master read fails at runtime (condition observed in Desktop)

Consultant slicer sample: `CNS-01 - not in entity master`, `CNS-02 - not in entity master`, `CNS-03 - not in entity master`
- consultant fallback names: **20 of 20** - the refresh still succeeds, no error shown (silent `try ... otherwise Empty`).

| Entity | Expected | Resolved | Unresolved | Fallback names | Status |
|---|---|---|---|---|---|
| Consultant (DimConsultant) | 20 | 0 | 20 | 20 | FAIL |
| Consultant name on KPI rows (FactKPI) | 20 | 0 | 20 | 20 | FAIL |
| Project (DimProject) | 99 | 0 | 99 | 99 | FAIL |
| Contractor (DimProject) | 12 | 0 | 12 | 99 | FAIL |
| Department (DimProject) | 4 | 0 | 4 | 0 | FAIL |
| Operation area (DimProject) | 4 | 0 | 4 | 0 | FAIL |

## 2. AFTER - V3.3.1 when a master read fails

- Refresh stops with PDC.EntityMaster error: simulated read failure for consultants_master.csv
- No fallback names are loaded; the message names the file and the reason.

## 3. AFTER - V3.3.1 with the distributed master files (expected owner result)

| Entity | Expected | Master rows | Keys in data | Join matches | Resolved | Unresolved | Fallback names | Status |
|---|---|---|---|---|---|---|---|---|
| Consultant (DimConsultant) | 20 | 20 | 20 | 20 | 20 | 0 | 0 | PASS |
| Consultant name on KPI rows (FactKPI) | 20 | 20 | 20 | 474903 | 20 | 0 | 0 | PASS |
| Project (DimProject) | 99 | 99 | 99 | 99 | 99 | 0 | 0 | PASS |
| Contractor (DimProject) | 12 | 12 | 12 | 99 | 12 | 0 | 0 | PASS |
| Department (DimProject) | 4 | 4 | 4 | 99 | 4 | 0 | 0 | PASS |
| Operation area (DimProject) | 4 | 4 | 4 | 99 | 4 | 0 | 0 | PASS |

**Total unmatched entities: 0** (expected 0).

## 4. Master files found and parsed

| Query | File | Rows | Duplicate keys | Required columns |
|---|---|---|---|---|
| Entity_Consultants_Raw | consultants_master.csv | 20 | 0 | Consultant_ID, Consultant_Name |
| Entity_Contractors_Raw | contractors_master.csv | 12 | 0 | Contractor_ID, Contractor_Name, Contractor_Display_Name |
| Entity_ContractorSourceMap_Raw | contractor_source_map.csv | 12 | 0 | Source_Contractor_Name, Contractor_ID |
| Entity_Departments_Raw | departments_master.csv | 4 | 0 | Department_Code, Department_Name |
| Entity_OperationAreas_Raw | operation_areas_master.csv | 4 | 0 | Operation_Area_Code, Operation_Area_Name |
| Entity_ProjectCatalogue_Raw | project_name_catalogue.csv | 1980 | 0 | Operation_Area_Code, Department_Code, Slot, Project_Name |
| Entity_Projects_Raw | projects_master.csv | 99 | 0 | Contract_No, Project_Name |

## 5. Consultant identities (governed master, unchanged)

| Consultant_ID | Display name |
|---|---|
| CNS-01 | Faisal Ahmed Al-Qahtani |
| CNS-02 | Abdullah Fawaz Al-Harbi |
| CNS-03 | Khalid Mohammed Al-Dosari |
| CNS-04 | Omar Saad Al-Shammari |
| CNS-05 | Ahmed Nasser Al-Otaibi |
| CNS-06 | Abdulrahman Saleh Al-Zahrani |
| CNS-07 | Sultan Fahad Al-Mutairi |
| CNS-08 | Turki Ibrahim Al-Ghamdi |
| CNS-09 | Nawaf Ali Al-Rashidi |
| CNS-10 | Majed Abdullah Al-Shehri |
| CNS-11 | Yasser Hassan Al-Yami |
| CNS-12 | Fahad Mansour Al-Anazi |
| CNS-13 | Bandar Saud Al-Subaie |
| CNS-14 | Mishal Abdulaziz Al-Dossary |
| CNS-15 | Saud Mohammed Al-Otaibi |
| CNS-16 | Ibrahim Khalid Al-Ghamdi |
| CNS-17 | Ziyad Ahmed Al-Qahtani |
| CNS-18 | Abdulaziz Nasser Al-Harbi |
| CNS-19 | Mohammed Faisal Al-Shammari |
| CNS-20 | Saleh Abdullah Al-Zahrani |

Required examples: CNS-01 -> Faisal Ahmed Al-Qahtani (PASS); CNS-02 -> Abdullah Fawaz Al-Harbi (PASS); CNS-03 -> Khalid Mohammed Al-Dosari (PASS)

## 6. Negative controls (the gate must fail; it must never fall back silently)

| Control | Expected | Observed | Detail | Result |
|---|---|---|---|---|
| Missing consultants_master.csv | FAIL | FAIL | refresh stops: PDC.EntityMaster - Entity master file not found: <pDataRoot>/master\consultants_master.csv | PASS |
| Renamed key header (Consultant_ID -> ConsultantID) | FAIL | FAIL | refresh stops: PDC.EntityMaster - consultants_master.csv: required column(s) missing: Consultant_ID | PASS |
| Duplicate consultant key (CNS-01 twice) | FAIL | FAIL | refresh stops: PDC.EntityMaster - consultants_master.csv: duplicate key(s) CNS-01 | PASS |
| Header-only consultants master (no rows) | FAIL | FAIL | refresh stops: PDC.EntityMaster - consultants_master.csv contains no data rows | PASS |
| Contractor CTR-05 removed from contractors_master.csv | FAIL | FAIL | Contractor (DimProject): unresolved 1 ['CTR-05'] | PASS |
| Unknown consultant ID in data (CNS-99) | FAIL | FAIL | Consultant (DimConsultant): unresolved 1 ['CNS-99']; Consultant name on KPI rows (FactKPI): unresolved 1 ['CNS-99'] | PASS |
| Department code missing from departments_master.csv | FAIL | FAIL | Department (DimProject): unresolved 1 ['Thermal'] | PASS |
| pDataRoot pointing one level too high (no master folder) | FAIL | FAIL | refresh stops: PDC.EntityMaster - Entity master file not found: <parent of pDataRoot>/master\consultants_master.csv | PASS |
| POSITIVE: UTF-8 BOM + padded header names are tolerated | PASS | PASS | all entities resolved | PASS |

## 7. Static guards on the Power Query

| Check | Result |
|---|---|
| Entity_Consultants_Raw: reads via fnReadEntityMaster("consultants_master.csv") | PASS |
| Entity_Consultants_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_Consultants_Raw: no direct File.Contents | PASS |
| Entity_Consultants_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_Contractors_Raw: reads via fnReadEntityMaster("contractors_master.csv") | PASS |
| Entity_Contractors_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_Contractors_Raw: no direct File.Contents | PASS |
| Entity_Contractors_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_ContractorSourceMap_Raw: reads via fnReadEntityMaster("contractor_source_map.csv") | PASS |
| Entity_ContractorSourceMap_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_ContractorSourceMap_Raw: no direct File.Contents | PASS |
| Entity_ContractorSourceMap_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_Departments_Raw: reads via fnReadEntityMaster("departments_master.csv") | PASS |
| Entity_Departments_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_Departments_Raw: no direct File.Contents | PASS |
| Entity_Departments_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_OperationAreas_Raw: reads via fnReadEntityMaster("operation_areas_master.csv") | PASS |
| Entity_OperationAreas_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_OperationAreas_Raw: no direct File.Contents | PASS |
| Entity_OperationAreas_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_ProjectCatalogue_Raw: reads via fnReadEntityMaster("project_name_catalogue.csv") | PASS |
| Entity_ProjectCatalogue_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_ProjectCatalogue_Raw: no direct File.Contents | PASS |
| Entity_ProjectCatalogue_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| Entity_Projects_Raw: reads via fnReadEntityMaster("projects_master.csv") | PASS |
| Entity_Projects_Raw: no silent `otherwise Empty` / try | PASS |
| Entity_Projects_Raw: no direct File.Contents | PASS |
| Entity_Projects_Raw: duplicate keys raise (fnRequireUniqueKeys) | PASS |
| fnReadEntityMaster exists | PASS |
| fnReadEntityMaster uses Folder.Files(DataRoot) | PASS |
| fnReadEntityMaster has no try/otherwise | PASS |
| fnReadEntityMaster raises PDC.EntityMaster (not found / columns / no rows) | PASS |
| fnReadEntityMaster strips UTF-8 BOM from headers | PASS |
| fnRequireUniqueKeys raises on duplicates | PASS |
| FactData_Raw lists files via Folder.Files(DataRoot) (same data source as masters) | PASS |
| FactData_Raw still restricted to <DataRoot>\source\Consultants | PASS |
| No File.Contents on any entity master path in expressions | PASS |
| Entity_Resolution_Gate diagnostic query present | PASS |
| Source_Health master checks (CsvCheck) use fnReadEntityMaster | PASS |
| Fallback reporting kept (not suppressed) in FactData_Normalized/fnNormalizeContractors | PASS |
| PBI_QueryOrder lists the new queries | PASS |
| No fastCombine / privacy bypass added | PASS |
