# VISUAL_GEOMETRY_REGRESSION_REPORT

**Result: PASS** - before-state recorded in `BEFORE_fingerprint.json` before any V2.4.1 change; after-state computed from the release candidate by `tools/qa/release_fingerprint.py`.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Visual geometry identical on ALL pages (x, y, width, height, z, tab order, type; page canvas) | **PASS** | 7 pages, 269 visuals compared; differences: none |
| 2 | Report files: only the documented, authorised files changed | **PASS** | 281 files compared; changed: ['PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json']; unauthorised: none |
| 3 | All existing measures unchanged (expression, format, folder) | **PASS** | 177 measures compared; changed: none; added: none |
| 4 | Relationships unchanged | **PASS** | 16 compared; removed none; added none |
| 5 | No existing column removed or retyped | **PASS** | removed: none; retyped: none |

## Per-page geometry (before = after)

| Page | Canvas | Visuals | Geometry differences |
|---|---|---|---|
| Executive Overview (`845358614650a1624700`) | 1280 x 1558 FitToWidth | 44 | 0 |
| Operation Area Performance (`1d14f92274e72e0e1204`) | 1280 x 1450 FitToWidth | 21 | 0 |
| Consultant Performance Intelligence (`a91c7e26b53d405fb183`) | 1280 x 1720 FitToWidth | 60 | 0 |
| Project & Contractor Performance (`c162e60030ed50058770`) | 1280 x 1510 FitToWidth | 35 | 0 |
| Risk & Exceptions (`c4f21cceb79835b9c77e`) | 1280 x 1398 FitToWidth | 32 | 0 |
| Model Assurance (`b3e7f1a2c4d5e6f708192a`) | 1280 x 1398 FitToWidth | 52 | 0 |
| KPI Governance & Readiness (`e2e87abe0a37b616f881`) | 1280 x 1258 FitToWidth | 25 | 0 |

## Authorised report-file changes

* `PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json`

## Model objects added (additive, entity normalization)

* DimConsultant[Consultant_Display_Name]
* DimConsultant[Consultant_Short_Name]
* DimConsultant[Consultant_Name_Source]
* DimConsultant[Entity_Source_Type]
* DimProject[Department_Code]
* DimProject[Department_Short_Name]
* DimProject[Operation_Area_Name]
* DimProject[Contractor_ID]
* DimProject[Contractor_Full_Name]
* DimProject[Contractor_Short_Name]
* DimProject[Contractor_Entity_Source_Type]
* DimProject[Contractor_Binding_Method]
* DimProject[Project_Short_Name]
* DimProject[Site_Location]
* DimProject[Project_Type]
* DimProject[Voltage_Level]
* DimProject[Project_Status]
* DimProject[Project_Entity_Source_Type]
* DimProject[Project_Binding_Method]
* DimProject[Project_Name_Source]
* DimProject[Contractor_Name_Source]
* FactKPI[Department_Code]
* FactKPI[Contractor_ID]
* FactKPI[Consultant_Name_Source]
* FactKPI[Project_Name_Source]
* FactKPI[Contractor_Name_Source]
