# SOURCE_MANIFEST — V2.4.1 Entity Normalization

All paths are relative to **`pDataRoot`** (default `C:\PDC_HSSE\Data` = the `Data\` folder of this package).
Path configuration lives in ONE place — the semantic model expressions `pDataRoot → DataRoot → FilePath_* / FolderPath_*`.

| ID | Expected location (under pDataRoot) | Requirement | Included in ZIP | Verification | Power Query path → query | Feeds |
|---|---|---|---|---|---|---|
| SRC-01 | `source\PDC_KPI_Dashboard_DEMO.xlsx` | Required | **NO — MISSING** | MISSING — not supplied | FilePath_KPI_Master → KPI_Master_Raw, Calendar_Raw | DimKPI → FactKPI; DimWeek → ReportingWeek |
| SRC-02 | `documentation\KPI_Direction_Change_Log.xlsx` | Required | **NO — MISSING** | MISSING — not supplied | FilePath_KPI_Governance → KPI_Governance_Raw | DimKPI (Is_Rated, approved direction) → FactKPI |
| SRC-03 | `source\Consultants\<consultant>\Data_Export.csv` | Required (one per consultant; baseline 20) | **NO — MISSING** | MISSING — not supplied | FilePath_Fact_Data (folder) → FactData_Raw | FactKPI, DimProject, DimConsultant |
| SRC-04 | `master\consultants_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 20 row(s), required columns present | FilePath_Consultant_Master → Entity_Consultants_Raw | DimConsultant, FactKPI[Consultant_Name] |
| SRC-07 | `master\contractors_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 12 row(s), required columns present | FilePath_Contractor_Master → Entity_Contractors_Raw | fnNormalizeContractors → DimProject, FactKPI |
| SRC-08 | `master\project_name_catalogue.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 1980 row(s), required columns present | FilePath_Project_Catalogue → Entity_ProjectCatalogue_Raw | DimProject (catalogue binding) → FactKPI[Project_Name] |
| SRC-09 | `master\departments_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 4 row(s), required columns present | FilePath_Department_Master → Entity_Departments_Raw | fnNormalizeDepartments → DimProject, FactKPI |
| SRC-10 | `master\operation_areas_master.csv` | Required (governed entity master - packaged) | YES | VERIFIED — 4 row(s), required columns present | FilePath_Operation_Area_Master → Entity_OperationAreas_Raw | DimProject[Operation_Area_Name] |
| SRC-11 | `master\projects_master.csv` | Optional (frozen bindings; header-only = catalogue binding) | YES | VERIFIED — 0 row(s), required columns present | FilePath_Project_Master → Entity_Projects_Raw | DimProject (frozen names take precedence) |
| SRC-12 | `master\contractor_source_map.csv` | Optional (exported name → Contractor_ID) | YES | VERIFIED — 12 row(s), required columns present | FilePath_Contractor_Source_Map → Entity_ContractorSourceMap_Raw | fnNormalizeContractors |
| SRC-05 | `source\Consultants\<consultant>\Submission_Register.csv` | Optional | no | not supplied (optional — refresh does not need it) | FolderPath_Consultants → Submission_Register_Raw | Fact_ConsultantSubmission |
| SRC-06 | `source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` | Not required (folder anchor only) | no | not supplied (not needed) | FilePath_Fact_Data | none — its folder locates Consultants\ |

## Required schema (what refresh needs)

* `source\PDC_KPI_Dashboard_DEMO.xlsx` — sheet **'01 KPI Master'**, header on row 5: `KPI_Code`, `Source_ID`, `Data_Sheet_KPI_Name`, `Definition_Sheet_KPI_Name`, `Description`, `KPI_Domain`, `Indicator_Nature`, `Business_Line`, `Operating_Area`, `Department`, `Mapping_Status`, `Frequency`, `Calculation_Method`, `Proposed_Unit_Review`, `Performance_Direction`, `Target`, `RAG_Thresholds`, `Data_Owner`, `Source_System`, `Evidence_Requirement`, `Data_Readiness_Score`, `Readiness_Status`, `Issue_Note`, `Source_File`, `Dashboard_KPI_List`
* `source\PDC_KPI_Dashboard_DEMO.xlsx` — sheet **'03 Submission Calendar'**, header on row 5: `Week_No`, `Week_Label`, `Source_Column`, `Reporting_Year`, `Week_Start`, `Week_End`, `Input_Open_DateTime`, `Submission_Deadline`, `Calculated_Status`, `Original_Protection_State`, `Automation_Action`, `Notes`, `Column13`, `Dashboard_Week_List`, `Control_Note`, `Selected_Week_No`
* `documentation\KPI_Direction_Change_Log.xlsx` — sheet **'Change Log'**, header on row 4: `KPI_Code`, `KPI_Name`, `KPI_Domain`, `Old_Direction`, `New_Direction`, `Rated_in_RAG`, `Action`, `Reason`, `Current_Target`
* `source\Consultants\<consultant>\Data_Export.csv` — header row: `Record_Key`, `Consultant_ID`, `Consultant_Name`, `Contract_No`, `Project_Name`, `Contractor_Name`, `Operating_Area`, `Department`, `Performance_Profile`, `KPI_Code`, `Source_ID`, `KPI_Name`, `Reporting_Year`, `Week_No`, `Week_Label`, `KPI_Value`, `Target`, `Achievement_Pct`, `Status_Key`, `RAG_Status`, `Deficiency`, `Corrective_Action`, `Action_Owner`, `Due_Date`, `Closure_Status`, `Source_File`, `Demo_Flag`
* `master\consultants_master.csv` — header row: `Consultant_ID`, `Consultant_Name`, `Consultant_Display_Name`, `Consultant_Short_Name`, `Consultant_Company`, `Entity_Source_Type`
* `master\contractors_master.csv` — header row: `Contractor_ID`, `Contractor_Name`, `Contractor_Display_Name`, `Contractor_Short_Name`, `Entity_Source_Type`
* `master\project_name_catalogue.csv` — header row: `Operation_Area_Code`, `Department_Code`, `Slot`, `Project_Name`, `Project_Short_Name`, `Site_Location`, `Project_Type`, `Voltage_Level`, `Entity_Source_Type`
* `master\departments_master.csv` — header row: `Department_Code`, `Department_Name`, `Department_Short_Name`, `Entity_Source_Type`
* `master\operation_areas_master.csv` — header row: `Operation_Area_Code`, `Operation_Area_Name`, `Operation_Area_Short_Name`, `Entity_Source_Type`
* `master\projects_master.csv` — header row: `Contract_No`, `Project_Name`, `Project_Short_Name`, `Site_Location`, `Project_Type`, `Voltage_Level`, `Project_Status`, `Entity_Source_Type`
* `master\contractor_source_map.csv` — header row: `Source_Contractor_Name`, `Contractor_ID`

`Column13` in the calendar sheet is the name Power Query gives a blank header in column 13; the current query requires it to exist.

## Status

**No source files were supplied to the build, so none are packaged.** Nothing synthetic was created. Copy your files into `Data\` or point `pDataRoot` at your existing folder (README_SETUP step 3).

The governed **entity master** (`Data\master\`, SRC-04 and SRC-07 to SRC-12) IS packaged: it holds display names only (owner-approved illustrative consultant names, fictional contractor names, illustrative project names, department and area labels) - no performance data. If `pDataRoot` points elsewhere, copy the `master` folder there too (SOURCE_CONFIGURATION_GUIDE.md).

Data credentials / privacy levels are stored per machine by Power BI Desktop and are never part of a PBIP.
