# Power BI Desktop acceptance checklist V3.3

**Status: NOT TESTED.** No Power BI Desktop is available in the build environment. Every item below is open until a reviewer runs
it on Windows with Power BI Desktop (current version) and records the result. Static QA passing does not mean a check passes.

Reviewer: ____________  Date: ________  Desktop version: ____________  Display scaling: ____ %

## A. Open and refresh
| ID | Check | Pass / Fail / Note |
|---|---|---|
| D-OP-01 | Extract the ZIP to a short local path; open `01_PowerBI_Project/PDC KPI Dashboard.pbip` - no error | |
| D-OP-02 | Transform data > Edit parameters > `pDataRoot` = extracted `02_Data_V3.2` folder; Refresh completes | |
| D-OP-03 | Model Assurance: 474,903 fact rows; 39 weeks; 99 projects; 20 consultants; 12 contractors; 123 KPIs | |
| D-OP-04 | 7 pages present in the original order; Model Assurance visibility as in V3.2 | |
| D-OP-05 | Default week shown = Week39 on every page | |
| D-OP-06 | Provenance banner reads "DEMO / SYNTHETIC SOURCE (Demo_Flag = DEMO) ..." on every page | |
| D-OP-07 | Header subtitles end with "Release V3.3" | |

## B. Text fit (actual rendering)
| ID | Check | |
|---|---|---|
| D-TF-01 | Consultant page, card `Consultant` (a01): select each of the 20 consultants - full name on one line, no ellipsis; also none selected ("All consultants - select one") and two selected ("Multiple consultants selected") | |
| D-TF-02 | Consultant, Department, Contractor, Project slicers: open dropdown - longest names fully visible; header text not cut | |
| D-TF-03 | Every card label on every page fully visible (wrapped lines not clipped at the bottom) | |
| D-TF-04 | Section F register cards show "Source Not Connected", "Evidence requirement not stated", "Not Defined - Submission Cut-off Pending" in full | |
| D-TF-05 | Risk page charts: full project, contractor and department names on the category axis (no "..."); Area and KPI Governance KPI-domain charts show "Emergency and Crisis Management" in full | |
| D-TF-06 | Management Focus table wraps all prompts; nothing cut at the bottom | |
| D-TF-07 | Project page: consultant card, contractor card, project slicer with "Khamis Mushait Generator Step-Up Transformer Replacement" | |
| D-TF-08 | Section labels and notes: no clipped descenders (g, y, p) | |
| D-TF-09 | Negative numbers and long numbers (e.g. weekly change, 474,903) fit their cards | |
| D-TF-10 | Repeat D-TF-01..03 at 125% and 150% Windows display scaling | |

## C. Layout
| ID | Check | |
|---|---|---|
| D-LY-01 | No visual overlaps another (except slicers on the header band) | |
| D-LY-02 | Cards in a row align top and bottom; equal-family rows have equal widths | |
| D-LY-03 | Scrolling each page: no blank gaps larger than one section gap; no visual beyond the page bottom | |
| D-LY-04 | Tab order (Selection pane > Tab order) follows the visual reading order on each page | |

## D. Function (must be unchanged from V3.2)
| ID | Check | |
|---|---|---|
| D-FN-01 | Each slicer filters its page; cross-filtering between visuals as in V3.2 | |
| D-FN-02 | Right-click a project (Consultant D table, Area projects table) > Drill through > Project & Contractor Performance; Back button returns | |
| D-FN-03 | Consultant comparison table (section C) click focuses the page as before | |
| D-FN-04 | Section F shows "Governance Pending" accountability text; no personal consultant score anywhere | |
| D-FN-05 | Risk page separates performance exceptions from data-quality items; missing data never shown red | |
| D-FN-06 | KPI Governance: pending KPIs shown as pending, not approved | |
| D-FN-07 | Export to PDF of each page: nothing cut at page bottom (canvas heights grew) | |

## E. Sign-off
Final visual acceptance: ☐ accepted ☐ accepted with changes ☐ rejected - Owner: ____________
