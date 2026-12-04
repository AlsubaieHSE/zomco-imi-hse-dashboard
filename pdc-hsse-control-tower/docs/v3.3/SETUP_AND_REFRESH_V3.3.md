# Setup and refresh V3.3

Needs only Power BI Desktop (Windows). No Python, Git or other developer tool is required to open or view the report.

1. Copy `PDC_HSSE_Executive_Control_Tower_V3.3.zip` (for example through Teams) and extract it to a short local path
   (long paths can exceed Windows limits).
2. Open `01_PowerBI_Project/PDC KPI Dashboard.pbip` in Power BI Desktop.
3. Transform data > Edit parameters > `pDataRoot` = the full path of the extracted `02_Data_V3.2` folder (the folder that contains
   `source`, `master` and `documentation`). The parameter default `C:\PDC_HSSE\Data` is only a placeholder.
4. Close & Apply / Refresh (about 475,000 fact rows; allow several minutes).
5. Run `03_Acceptance/DESKTOP_ACCEPTANCE_CHECKLIST_V3.3.md`.

Data are the unchanged V3.2 package: weeks 1-38 SYNTHETIC_HISTORICAL_PROTOTYPE, week 39 RECONCILED_CONSULTANT_DEMONSTRATION,
every row Demo_Flag = DEMO. The twenty week-39 consultant workbooks are in `02_Data_V3.2_Workbooks` (reference only; Power BI reads
the CSV exports).

Re-running the V3.3 engineering (P&TS build machine, Python 3.10+, Pillow, openpyxl): from a V3.2 checkout
`python3 tools/build_v33_layout.py . <data_root>` then `python3 tools/qa/v33_visual_qa.py . <data_root> out.json`. The builder refuses
to run on anything but the V3.2 report geometry.

Power BI Desktop refresh: **NOT TESTED** in the build environment.
