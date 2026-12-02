# POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST: V2.4.1 Entity Normalization (on V2.4 Executive Design Perfection)

**Open only:** `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` from **PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization.zip**.

Every page except Consultant Performance Intelligence shows **"Release V2.4"** at the end of its header subtitle - V2.4.1 deliberately changes no visual text. You have the V2.4.1 copy if `C:\PDC_HSSE\Data\master\` exists and the Power Query pane lists the `Entity_*` queries. Archive the old `PDC_KPI_Dashboard_1` folder.

**Status:** static checks only. Every item below is **REQUIRES DESKTOP VALIDATION** until you tick it.

## V2.4.1 Entity Normalization - check these first

- [ ] **E-1** The report opens **empty** until you refresh (no saved data is shipped). Refresh succeeds.
- [ ] **E-2** `Source_Health`: rows 6 and 9-12 (entity master) = **OK**.
- [ ] **E-3** Query `Entity_Normalization_Check`: all **16 rows = PASS**.
- [ ] **E-4** Query `Entity_Master_Review`: no `UNMAPPED`, `COLLISION` or `PLACEHOLDER_REMAINING`.
- [ ] **E-5** No page shows a "Demo Consultant", "Demo Contractor" or "Demo Project" name. The DEMO / SYNTHETIC provenance wording is still shown (expected).
- [ ] **E-6** Consultant slicer lists the 20 approved names (CNS-01 Faisal Ahmed Al-Qahtani ... CNS-20 Saleh Abdullah Al-Zahrani).
- [ ] **E-7** Contractor names end in "(fictional)"; department names read General & New Business / Renewable Energy / Renewable Energy Interconnection / Thermal; area codes unchanged.
- [ ] **E-8** Project & Contractor Performance opens with **all projects** in the project slicer (the stale saved selection was removed).
- [ ] **E-9** Frozen Consultant page, profile card: does the selected consultant's name show fully or with "..."? (owner decision - `VISUAL_GEOMETRY_REGRESSION_REPORT.md`)
- [ ] **E-10** Long project / contractor names in the 22 entity-name visuals (list in `VISUAL_GEOMETRY_REGRESSION_REPORT.md`): note any you find hard to read.
- [ ] **E-11** Freeze the project names (`FULL_PROJECT_MASTER.md`); after the next refresh every row of `Entity_Project_Master` reads `Frozen: projects_master.csv`.
- [ ] **E-12** KPI values unchanged: the Executive Overview headline figures equal those you saw in V2.4 for the same week.

## 0. Setup (README_SETUP.md)

- [ ] **S-1** Unblock the ZIP and extract it to `C:\`.
- [ ] **S-2** Sources are in `C:\PDC_HSSE\Data`, or `pDataRoot` is set.
- [ ] **S-3** In `Source_Health`, every Required row is OK.
- [ ] **S-4** Refresh succeeds.

## 1. Version and structure

- [ ] **V-1** The report opens on **Executive Overview**.
- [ ] **V-2** Seven tabs: Executive Overview, Operation Area Performance, Consultant Performance Intelligence, Project & Contractor Performance, Risk & Exceptions, (Model Assurance, hidden), KPI Governance & Readiness.
- [ ] **V-3** "Release V2.4" appears in the header of every page except Consultant Performance Intelligence.

## 2. Consultant Performance Intelligence (frozen, approved v2.2)

- [ ] **C-1** It looks identical to the version you approved. Compare against your screenshot.
- [ ] **C-2** Test the frozen page with a long-named consultant and with a missing-data week. For each static prediction below, tick whether the text shows fully or with "…". Send me the list: I will propose before/after geometry for your approval. Nothing on this page changes without it.

| ID | Visual | Element | Worst-case text | Rendered |
|---|---|---|---|---|
| CPI-01 | `c1b2c3d4e5f6a7b80002` | slicer header 10pt (single line) | "Operation Area" | ☐ full ☐ truncated |
| CPI-02 | `c1b2c3d4e5f6a7b80004` | slicer header 10pt (single line) | "Reporting Week" | ☐ full ☐ truncated |
| CPI-03 | `c8e7d4f6a2b903c1d057` | textbox (wraps) | "Sections A-E show the performance of PROJECTS assigned to the consultant - not a personal " | ☐ full ☐ truncated |
| CPI-04 | `cpi22000000000000a01` | card value [Consultant Display Name] 13pt | "Abdulrahman Mohammed Al-Shehri" | ☐ full ☐ truncated |
| CPI-05 | `cpi22000000000000a02` | card value [Consultant Company Display] 11pt | "Dar Al-Handasah Engineering Consultants" | ☐ full ☐ truncated |
| CPI-06 | `cpi22000000000000a06` | card value [Operation Areas Covered] 12pt | "COA, EOA, SOA, WOA" | ☐ full ☐ truncated |
| CPI-07 | `cpi22000000000000a08` | card value [Reporting Week Display] 13pt | "Week key 202639" | ☐ full ☐ truncated |
| CPI-08 | `cpi22000000000000a09` | card value [Portfolio Reporting Status] 11pt | "All reporting; 1,234 values missing" | ☐ full ☐ truncated |
| CPI-09 | `cpi22000000000000b11` | card label 9pt (wraps) | "Portfolio achievement (project-weighted, provisional)" | ☐ full ☐ truncated |
| CPI-10 | `cpi22000000000000b19` | card value [Performance Trend] 13pt | "No comparable prior week" | ☐ full ☐ truncated |
| CPI-11 | `cpi22000000000000e02` | card label 8pt (wraps) | "Raw change (pp, all data)" | ☐ full ☐ truncated |
| CPI-12 | `cpi22000000000000e04` | card label 8pt (wraps) | "Critical movement (count)" | ☐ full ☐ truncated |
| CPI-13 | `cpi22000000000000e05` | card label 8pt (wraps) | "Recurring critical (2 wks)" | ☐ full ☐ truncated |
| CPI-14 | `cpi22000000000000f01` | card value [Management Focus] 11pt | "Review 12 project(s) breaching the provisional attention rule  |  Investigate 1,234 KPI(s)" | ☐ full ☐ truncated |
| CPI-15 | `cpi22000000000000g01` | textbox (wraps) | "Consultant Accountability Framework - Governance Pending / No individual consultant score " | ☐ full ☐ truncated |
| CPI-16 | `cpi22000000000000n0b` | textbox (wraps) | "Rates = assessments in status / rated assessments (On Target + At Risk + Critical) for the" | ☐ full ☐ truncated |
| CPI-17 | `cpi22000000000000n0f` | textbox (wraps) | "First four cards: consultant Data_Export (connected) - denominator = exported KPI rows. La" | ☐ full ☐ truncated |
| CPI-18 | `cpi22000000000000r05` | card value [Submission Coverage Display] 11pt | "No register rows for week" | ☐ full ☐ truncated |
| CPI-19 | `cpi22000000000000r06` | card value [Input Completion Display] 11pt | "Required inputs not stated" | ☐ full ☐ truncated |
| CPI-20 | `cpi22000000000000r07` | card value [Evidence Completeness Display] 11pt | "Evidence requirement not stated" | ☐ full ☐ truncated |
| CPI-21 | `cpi22000000000000r08` | card value [Locally Ready Display] 11pt | "No register rows for week" | ☐ full ☐ truncated |
| CPI-22 | `cpi22000000000000r09` | card value [Late Submissions Display] 10pt | "Not Defined - Submission Cut-off Pending" | ☐ full ☐ truncated |

## 3. Text visibility on the upgraded pages (static prediction: 0 truncations)

Test each page with Week39, then with a long consultant name, a long project name, a long contractor name, and a week without a prior week.

- [ ] **T-1** **Executive Overview:** executive signal line; the 8 tiles and their context lines; recommendations table rows wrap.
- [ ] **T-2** **Regional:** the "Focus area" slicer header; the area scorecard headers wrap.
- [ ] **T-3** **Project:** "Project in focus", contractor, consultant and department cards show the full names.
- [ ] **T-4** **Risk:** the disclaimer banner fits in two lines.
- [ ] **T-5** **KPI Governance:** the mandatory-framework banner fits.
- [ ] **T-6** **Model Assurance:** section labels and the notes box.
- [ ] **T-7** No "…" on any card label or value on the six upgraded pages. Write down any that appear (visual name from the selection pane): ________

## 4. Layout

- [ ] **L-1** On every upgraded page the banner row lines up with the approved page (same height and split).
- [ ] **L-2** Card rows have equal sizes; no visual overlaps another; nothing is cut off at the right edge in Fit to width.
- [ ] **L-3** Check at View → Fit to width and at Actual size, and at Windows display scaling 100% and 125% / 150% if available.

## 5. Function

- [ ] **F-1** Week slicer: all cards move together; the prior-week items show for weeks after Week 1.
- [ ] **F-2** **Executive Overview:** right-click a priority project → Drill through → Project & Contractor Performance; Back returns.
- [ ] **F-3** **Regional:** the Focus area slicer changes sections D–E only; the matrix expands.
- [ ] **F-4** **Project:** the profile fills after drill-through from COA and EOA projects; recurrence and streak show for one project.
- [ ] **F-5** **Risk:** the queue is sorted by streak; drill-through works.
- [ ] **F-6** **KPI Governance:** "Achievement (governed only)" is blank for non-governed KPIs.
- [ ] **F-7** **Model Assurance:** Required sources not OK = 0; entity counts recorded: consultants ___ / projects ___ / contractors ___.
- [ ] **F-8** Visuals render: the matrix, the 100% stacked bar and the recommendations table.

## 6. Performance and consistency

- [ ] **PF-1** Performance analyzer on Risk & Exceptions: note any visual over 5 s: ____
- [ ] **PF-2** "Achievement (KPI-weighted)" for Week39 with no filters is equal on Executive, Consultant and Project pages.

## 7. PDF

- [ ] **P-1** Complete `PDF_EXPORT_ACCEPTANCE_CHECKLIST.md`.

Report failures with their ID and a photo (error dialogs with **Show details** open).
