# Data folder (= pDataRoot)

The **source files** were not supplied with the release (see `..\SOURCE_MANIFEST.md`), so `source\` and `documentation\` are empty.
No placeholder or synthetic files are provided — a missing file must fail visibly, not be hidden.

`master\` **is included**: the governed entity master (display names only - no performance data). The model reads it from
`<pDataRoot>\master\`. Edit names there, never in the dashboard (see `..\SOURCE_CONFIGURATION_GUIDE.md`).

Place the files exactly here (names are case-insensitive on Windows, but spelling must match):

```
Data\
├─ master\                                         INCLUDED  governed entity master (V2.4.1)
│   ├─ consultants_master.csv                     REQUIRED  Consultant_ID -> person name (owner-approved, illustrative)
│   ├─ contractors_master.csv                     REQUIRED  Contractor_ID -> fictional company name
│   ├─ project_name_catalogue.csv                 REQUIRED  illustrative project names per Operation Area x Department
│   ├─ departments_master.csv                     REQUIRED  department code -> label
│   ├─ operation_areas_master.csv                 REQUIRED  area code -> full name
│   ├─ projects_master.csv                        optional  FROZEN Contract_No -> project (header only until you freeze it)
│   ├─ contractor_source_map.csv                  optional  exported contractor name -> Contractor_ID
│   └─ entity_master.csv / entity_master.json     informational consolidated export (not read by the model)
├─ source\
│   ├─ PDC_KPI_Dashboard_DEMO.xlsx                 REQUIRED  sheets '01 KPI Master' and '03 Submission Calendar'
│   ├─ Consultants\
│   │   └─ <consultant folder>\Data_Export.csv     REQUIRED  one per consultant (baseline: 20), any sub-folder depth
│   │   └─ <consultant folder>\Submission_Register.csv   optional
└─ documentation\
    └─ KPI_Direction_Change_Log.xlsx               REQUIRED  sheet 'Change Log'
```

`source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` is **not** required: the model only uses its folder location.

Or set `pDataRoot` to your existing folder that already has this layout - and copy `master\` into it.
