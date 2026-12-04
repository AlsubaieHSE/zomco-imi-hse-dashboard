# Text-fit audit V3.3

**Status of these results: PREDICTED, static.** Computed by `tools/qa/textfit_v33.py` from real glyph advances of Liberation Sans (Arial metrics; Segoe UI is equal or narrower for Latin text) x 1.03 safety, the real card insets, and the worst legitimate text of every element. They are **not** Power BI Desktop rendering measurements; Desktop checks are in `DESKTOP_ACCEPTANCE_CHECKLIST_V3.3.md`.

## Worst-case catalogue

* entity values from the V3.2 data root: consultant 20, consultant_short 20, project 99, project_short 99, contractor 12, contractor_short 12, department 4, area_code 4, area_name 4, contract_no 99, kpi_name 123, kpi_domain 5, week_label 52, consultant_id 20
* every SWITCH/IF state of each text measure (selection states: one, multiple, none/blank; Not Rated; Source Not Connected; Governance Pending notes; Not Defined - Submission Cut-off Pending), largest dataset numbers (474,903; 12,177; 8,514), negative movements (-100.0, -12,177) and 999.9% achievement.
* longest values: consultant: "Abdulrahman Saleh Al-Zahrani"; project: "Khamis Mushait Generator Step-Up Transformer Replacement"; contractor: "Corvessa Electrical Projects (fictional)"; department: "Renewable Energy Interconnection"; kpi_name: "Number of major audit recommendation (Extreme or High) closed"; kpi_domain: "Emergency and Crisis Management"

## Result per page

| Page | V3.2 checked | V3.2 FAIL | V3.3 checked | V3.3 FAIL |
|---|---|---|---|---|
| Executive Overview | 76 | 29 | 76 | 0 |
| Operation Area Performance | 29 | 7 | 29 | 0 |
| Consultant Performance Intelligence | 101 | 66 | 100 | 0 |
| Project & Contractor Performance | 58 | 17 | 58 | 0 |
| Risk & Exceptions | 53 | 19 | 53 | 0 |
| Model Assurance | 92 | 44 | 92 | 0 |
| KPI Governance & Readiness | 40 | 14 | 40 | 0 |

Total: V3.2 196 predicted failures of 449; V3.3 **0** of 448.

## Required fix - consultant identity `cpi22000000000000a01`

V3.2: 200 x 74 px card, value 13 pt, text area 168 px; the longest name needed ~268 px (FAIL). V3.3: identity region 620 x 74 px at 16 pt, text area 600 px. No abbreviation, no smaller font, no neighbouring card overlapped (the profile is split into an identity row and a coverage row).

| Value (all 20 consultants + selection states) | Need px (16 pt bold proxy) | Available px | Result |
|---|---|---|---|
| Mohammed Faisal Al-Shammari | 330 | 600 | fits |
| Abdulrahman Saleh Al-Zahrani | 319 | 600 | fits |
| Multiple consultants selected | 305 | 600 | fits |
| Khalid Mohammed Al-Dosari | 297 | 600 | fits |
| Mishal Abdulaziz Al-Dossary | 296 | 600 | fits |
| All consultants - select one | 283 | 600 | fits |
| Saud Mohammed Al-Otaibi | 278 | 600 | fits |
| Abdulaziz Nasser Al-Harbi | 272 | 600 | fits |
| Saleh Abdullah Al-Zahrani | 271 | 600 | fits |
| Ibrahim Khalid Al-Ghamdi | 268 | 600 | fits |
| Majed Abdullah Al-Shehri | 263 | 600 | fits |
| Faisal Ahmed Al-Qahtani | 257 | 600 | fits |
| Omar Saad Al-Shammari | 256 | 600 | fits |
| Abdullah Fawaz Al-Harbi | 256 | 600 | fits |
| Fahad Mansour Al-Anazi | 255 | 600 | fits |
| Turki Ibrahim Al-Ghamdi | 253 | 600 | fits |
| Ziyad Ahmed Al-Qahtani | 253 | 600 | fits |
| Ahmed Nasser Al-Otaibi | 250 | 600 | fits |
| Sultan Fahad Al-Mutairi | 244 | 600 | fits |
| Bandar Saud Al-Subaie | 241 | 600 | fits |
| Yasser Hassan Al-Yami | 240 | 600 | fits |
| Nawaf Ali Al-Rashidi | 211 | 600 | fits |

Blank state: the measure returns "All consultants - select one" when nothing is selected and "Multiple consultants selected" for more than one; both are in the table.

## Slicers (consultant, department, contractor, project, area, week, KPI domain)

| Visual | Element | Worst text | Need | Available | Result |
|---|---|---|---|---|---|
| 5fba03cd4c71911b4e36 | slicer header (theme header 12pt semibold, single line) | Operation Area | 118.4 | 142 | PASS (predicted) |
| 5fba03cd4c71911b4e36 | slicer dropdown value [Operating_Area] 10pt | Multiple selections | 111.5 | 118 | PASS (predicted) |
| 8af12ebd41d80228c716 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| 8af12ebd41d80228c716 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| a0c1e2000000000000s1 | slicer header (theme header 12pt semibold, single line) | Focus area | 87.0 | 142 | PASS (predicted) |
| a0c1e2000000000000s1 | slicer dropdown value [Operating_Area] 10pt | Multiple selections | 111.5 | 118 | PASS (predicted) |
| a0c1e2000000000000s2 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| a0c1e2000000000000s2 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| c1b2c3d4e5f6a7b80002 | slicer header (theme header 12pt semibold, single line) | Operation Area | 118.4 | 142 | PASS (predicted) |
| c1b2c3d4e5f6a7b80002 | slicer dropdown value [Operating_Area] 10pt | Multiple selections | 111.5 | 118 | PASS (predicted) |
| c1b2c3d4e5f6a7b80003 | slicer header (theme header 12pt semibold, single line) | Consultant | 86.1 | 398 | PASS (predicted) |
| c1b2c3d4e5f6a7b80003 | slicer dropdown value [Consultant_Name] 10pt | Mohammed Faisal Al-Shammari | 194.2 | 374 | PASS (predicted) |
| c1b2c3d4e5f6a7b80004 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| c1b2c3d4e5f6a7b80004 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| cpi22000000000000s05 | slicer header (theme header 12pt semibold, single line) | Department | 91.6 | 398 | PASS (predicted) |
| cpi22000000000000s05 | slicer dropdown value [Department] 10pt | Renewable Energy Interconnection | 212.4 | 374 | PASS (predicted) |
| cpi22000000000000s06 | slicer header (theme header 12pt semibold, single line) | Contractor | 84.2 | 398 | PASS (predicted) |
| cpi22000000000000s06 | slicer dropdown value [Contractor_Name] 10pt | Dalvento Energy Contracting (fictional) | 233.6 | 374 | PASS (predicted) |
| f1b2c3d4e5f6a7b80002 | slicer header (theme header 12pt semibold, single line) | Operation Area | 118.4 | 142 | PASS (predicted) |
| f1b2c3d4e5f6a7b80002 | slicer dropdown value [Operating_Area] 10pt | Multiple selections | 111.5 | 118 | PASS (predicted) |
| f1b2c3d4e5f6a7b80003 | slicer header (theme header 12pt semibold, single line) | Project Name | 105.3 | 602 | PASS (predicted) |
| f1b2c3d4e5f6a7b80003 | slicer dropdown value [Project_Name] 10pt | Khamis Mushait Generator Step-Up Transformer Replacement | 377.7 | 578 | PASS (predicted) |
| f1b2c3d4e5f6a7b80004 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| f1b2c3d4e5f6a7b80004 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| c4f21cce0000000000s1 | slicer header (theme header 12pt semibold, single line) | Consultant Name | 135.5 | 602 | PASS (predicted) |
| c4f21cce0000000000s1 | slicer dropdown value [Consultant_Name] 10pt | Mohammed Faisal Al-Shammari | 194.2 | 578 | PASS (predicted) |
| c4f21cce0000000000s2 | slicer header (theme header 12pt semibold, single line) | Operation Area | 118.4 | 142 | PASS (predicted) |
| c4f21cce0000000000s2 | slicer dropdown value [Operating_Area] 10pt | Multiple selections | 111.5 | 118 | PASS (predicted) |
| c4f21cce0000000000s3 | slicer header (theme header 12pt semibold, single line) | Project Name | 105.3 | 614 | PASS (predicted) |
| c4f21cce0000000000s3 | slicer dropdown value [Project_Name] 10pt | Khamis Mushait Generator Step-Up Transformer Replacement | 377.7 | 590 | PASS (predicted) |
| c4f21cce0000000000s4 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| c4f21cce0000000000s4 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| x23masw0000000000001 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| x23masw0000000000001 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| 6b2569913c1c6f974736 | slicer header (theme header 12pt semibold, single line) | Reporting Week | 125.1 | 146 | PASS (predicted) |
| 6b2569913c1c6f974736 | slicer dropdown value [Week_Label] 10pt | Multiple selections | 111.5 | 122 | PASS (predicted) |
| 70f1203a4a98645a87a0 | slicer header (theme header 12pt semibold, single line) | KPI group (domain) | 152.9 | 242 | PASS (predicted) |
| 70f1203a4a98645a87a0 | slicer dropdown value [KPI_Domain] 10pt | Emergency and Crisis Management | 216.9 | 218 | PASS (predicted) |

## Model limits (stated, not hidden)

* Bar-chart category labels: assumed to get at most 30% of the chart width (Power BI's real limit depends on version and settings) - verify in Desktop (checklist D-TF-05).
* Table cells wrap; only the single-measure Management Focus table is height-checked; other tables scroll vertically by design.
* Textboxes: greedy word wrap at 1.3 line height.
