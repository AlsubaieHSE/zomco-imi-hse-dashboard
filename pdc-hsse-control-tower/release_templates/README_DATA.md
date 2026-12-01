# Data folder (= pDataRoot)

This folder is intentionally **empty**: the source files were not supplied with the release (see `..\SOURCE_MANIFEST.md`).
No placeholder or synthetic files are provided — a missing file must fail visibly, not be hidden.

Place the files exactly here (names are case-insensitive on Windows, but spelling must match):

```
Data\
├─ source\
│   ├─ PDC_KPI_Dashboard_DEMO.xlsx                 REQUIRED  sheets '01 KPI Master' and '03 Submission Calendar'
│   ├─ Consultants\
│   │   └─ <consultant folder>\Data_Export.csv     REQUIRED  one per consultant (baseline: 20), any sub-folder depth
│   │   └─ <consultant folder>\Submission_Register.csv   optional
│   └─ Master\Consultant_Master.csv                optional
└─ documentation\
    └─ KPI_Direction_Change_Log.xlsx               REQUIRED  sheet 'Change Log'
```

`source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx` is **not** required: the model only uses its folder location.

Or leave this folder empty and set `pDataRoot` to your existing folder that already has this layout.
