# Power BI Desktop Acceptance Checklist: V2.3 Executive Experience Upgrade

**Where:** your work laptop.
**Open this file:** `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip`

Your earlier upload was named `PDC_KPI_Dashboard_1.pbip`. Its content is identical to the launcher in this package, so either name works. Use the one inside *this* extracted package.

**Status:** this release has **not** been runtime-tested. It counts as validated only when every line below is ticked.

## 0. Setup (README_SETUP.md)

- [ ] **S-1** ZIP unblocked and extracted to `C:\` (gives `C:\PDC_HSSE\`).
- [ ] **S-2** Source files in `C:\PDC_HSSE\Data`, or `pDataRoot` set (Home → Transform data → Edit parameters).
- [ ] **S-3** Transform data → `Source_Health`: every *Required* row shows OK. Then Close & Apply.
- [ ] **S-4** Home → Refresh completes without errors.

## 1. Frozen page

- [ ] **DT-01** The report opens without schema or upgrade errors. The page tabs show the 7 pages in this order:
  1. Executive Overview
  2. Operation Area Performance
  3. Consultant Performance Intelligence
  4. Project & Contractor Performance
  5. Risk & Exceptions
  6. Model Assurance (hidden)
  7. KPI Governance & Readiness
- [ ] **DT-02** **Consultant Performance Intelligence looks exactly like the version you approved.** Compare it with your screenshot: layout, cards, colours, slicers, tables, and drill-through from its portfolio table.

## 2. Executive Overview (Executive Command Center)

- [ ] **EX-1** Executive signal headline and Data provenance banner show text.
- [ ] **EX-2** The 8 KPI tiles show a value, and the context line under each shows its comparison text.
- [ ] **EX-3** The status-mix bar shows 5 colours: green, amber, red, grey and light grey.
- [ ] **EX-4** The trend line shows achievement and critical rate up to Week 39.
- [ ] **EX-5** The area scorecard shows 4 rows, with the Trend column coloured.
- [ ] **EX-6** Right-click a priority project → **Drill through → Project & Contractor Performance**. The project opens; the Back button returns.
- [ ] **EX-7** The page navigator buttons open each visible page.

## 3. Operation Area Performance (Regional Intelligence)

- [ ] **OA-1** Changing **Focus area** changes sections D–E only. The scorecard, the comparison bars and both trend charts keep showing all 4 areas.
- [ ] **OA-2** The two trend charts draw one line per area.
- [ ] **OA-3** The matrix expands Area → Department → Project → KPI using the +/- buttons.
- [ ] **OA-4** Drill through from the Projects table works.

## 4. Project & Contractor Performance (Project Intelligence)

- [ ] **PR-1** With no project selected, "Project in focus" says *All projects in scope (n)*.
- [ ] **PR-2** After drill-through (from an EOA **and** a COA project), the profile shows contract, contractor, consultant, area and department.
- [ ] **PR-3** The KPI-group bar, the recurrence cards and the trend line respond to the project.
- [ ] **PR-4** The priority KPI table shows the Recurrence class and the Critical streak for a single project.
- [ ] **PR-5** The Back button returns to the source page.

## 5. Risk & Exceptions (Management Escalation)

- [ ] **RK-1** Newly / Recurring / Persistent / Resolved cards show numbers, or blank if no prior week exists.
- [ ] **RK-2** The four concentration bars are ranked (largest first).
- [ ] **RK-3** The attention queue is sorted by Critical streak; its Recurrence column is coloured.
- [ ] **RK-4** Drill through from the queue works.

## 6. KPI Governance & Readiness (was hidden "Page 1")

- [ ] **KG-1** The "Mandatory KPI framework - not loaded" banner is visible.
- [ ] **KG-2** Governance counts look plausible. *KPIs in catalogue* should equal *Distinct KPIs*.
- [ ] **KG-3** In the register, the *Achievement (governed only)* column is blank for KPIs whose governance state is not "Governed for rating".

## 7. Model Assurance (hidden author page)

- [ ] **MA-1** Sections 1–6 render. *Required sources not OK* = 0. *DimConsultant Duplicate Keys* = 0. *Project Attribute Conflicts* = 0.
- [ ] **MA-2** Record the counts: Distinct Consultant IDs = ___ (expected 20), Distinct Projects = ___ (expected 99), Distinct Contractors = ___ (expected 12).

## 8. Performance and consistency

- [ ] **PF-1** View → Performance analyzer → Refresh visuals on Risk & Exceptions. Note any visual over 5 s: ___. The recurrence and streak measures are the heaviest.
- [ ] **PF-2** For Week39 with no other filters, Executive Overview *Achievement (KPI-weighted)* equals Consultant page *Achievement (KPI-weighted)*, which equals Project page *Achievement* (all projects in scope).

## If something fails

Send Claude Code:
- a photo of the error dialog (with **Show details** open);
- the checklist ID;
- your Desktop version (Help → About).
