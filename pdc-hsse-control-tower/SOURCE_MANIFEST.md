# SOURCE_MANIFEST — V2.3 Executive Experience Upgrade

All paths are relative to **`pDataRoot`** (default `C:\PDC_HSSE\Data` = the `Data\` folder of this package).
Path configuration lives in ONE place — the semantic model expressions `pDataRoot → DataRoot → FilePath_* / FolderPath_*`.

| ID | Expected location (under pDataRoot) | Requirement | Included in ZIP | Verification | Power Query path → query | Feeds |
|---|---|---|---|---|---|---|
| SRC-01 | `source\PDC_KPI_Dashboard_DEMO.xlsx` | Required | **NO — MISSING** | MISSING — not supplied | FilePath_KPI_Master → KPI_Master_Raw, Calendar_Raw | DimKPI → FactKPI; DimWeek → ReportingWeek |
| SRC-02 | `documentation\KPI_Direction_Change_Log.xlsx` | Required | **NO — MISSING** | MISSING — not supplied | FilePath_KPI_Governance → KPI_Governance_Raw | DimKPI (Is_Rated, approved direction) → FactKPI |
| SRC-03 | `source\Consultants\<consultant>\Data_Export.csv` | Required (one per consultant; baseline 20) | **NO — MISSING** | MISSING — not supplied | FilePath_Fact_Data (folder) → FactData_Raw | FactKPI, DimProject, DimConsultant |
| SRC-04 | `source\Master\Consultant_Master.csv` | Optional | no | not supplied (optional — refresh does not need it) | FilePath_Consultant_Master → Consultant_Master_Raw | DimConsultant (company, verification) |
| SRC-05 | `source\Consultants\<consultant>\Submission_Register.csv` | Optional | no | not supplied (optional — refresh does not need it) | FolderPath_Consultants → Submission_Register_Raw | Fact_ConsultantSubmission |
| SRC-06 | `source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` | Not required (folder anchor only) | no | not supplied (not needed) | FilePath_Fact_Data | none — its folder locates Consultants\ |

## Required schema (what refresh needs)

* `source\PDC_KPI_Dashboard_DEMO.xlsx` — sheet **'01 KPI Master'**, header on row 5: `KPI_Code`, `Source_ID`, `Data_Sheet_KPI_Name`, `Definition_Sheet_KPI_Name`, `Description`, `KPI_Domain`, `Indicator_Nature`, `Business_Line`, `Operating_Area`, `Department`, `Mapping_Status`, `Frequency`, `Calculation_Method`, `Proposed_Unit_Review`, `Performance_Direction`, `Target`, `RAG_Thresholds`, `Data_Owner`, `Source_System`, `Evidence_Requirement`, `Data_Readiness_Score`, `Readiness_Status`, `Issue_Note`, `Source_File`, `Dashboard_KPI_List`
* `source\PDC_KPI_Dashboard_DEMO.xlsx` — sheet **'03 Submission Calendar'**, header on row 5: `Week_No`, `Week_Label`, `Source_Column`, `Reporting_Year`, `Week_Start`, `Week_End`, `Input_Open_DateTime`, `Submission_Deadline`, `Calculated_Status`, `Original_Protection_State`, `Automation_Action`, `Notes`, `Column13`, `Dashboard_Week_List`, `Control_Note`, `Selected_Week_No`
* `documentation\KPI_Direction_Change_Log.xlsx` — sheet **'Change Log'**, header on row 4: `KPI_Code`, `KPI_Name`, `KPI_Domain`, `Old_Direction`, `New_Direction`, `Rated_in_RAG`, `Action`, `Reason`, `Current_Target`
* `source\Consultants\<consultant>\Data_Export.csv` — header row: `Record_Key`, `Consultant_ID`, `Consultant_Name`, `Contract_No`, `Project_Name`, `Contractor_Name`, `Operating_Area`, `Department`, `Performance_Profile`, `KPI_Code`, `Source_ID`, `KPI_Name`, `Reporting_Year`, `Week_No`, `Week_Label`, `KPI_Value`, `Target`, `Achievement_Pct`, `Status_Key`, `RAG_Status`, `Deficiency`, `Corrective_Action`, `Action_Owner`, `Due_Date`, `Closure_Status`, `Source_File`, `Demo_Flag`
* `source\Master\Consultant_Master.csv` — header row: `Consultant_ID`, `Consultant_Name`, `Consultant_Company`, `Identity_Verification_Status`

`Column13` in the calendar sheet is the name Power Query gives a blank header in column 13; the current query requires it to exist.

## Status

**No source files were supplied to the build, so none are packaged.** Nothing synthetic was created. Copy your files into `Data\` or point `pDataRoot` at your existing folder (README_SETUP step 3).

Data credentials / privacy levels are stored per machine by Power BI Desktop and are never part of a PBIP.
