# EXECUTIVE_REPORTING_SPECIFICATION: V2.4

**Scope.** This specification defines six executive reports produced from the existing interactive pages, with selections and export settings. **No paginated (RDL) report has been built.** Section 8 evaluates that option as a separate, future reporting layer.

## 1. Common rules (all reports)

| Rule | Implementation |
|---|---|
| Reporting period visible | Every page has a single-select **Reporting Week** slicer in the header (default Week39). The executive signal and section labels say "selected week". |
| Provenance visible | The banner row shows **Data provenance** (Demo_Flag status) on every executive page. |
| No hover-only conclusions | Every conclusion is visible as text, a card or a table: the headline, recommendations table, attention status, recurrence class and trend. Tooltips only repeat values. |
| Portfolio ≠ personal accountability | Consultant reporting states that project results are portfolio performance. No personal score exists ("Governance Pending"). |
| Provisional logic labelled | The attention rule, project-weighted aggregation and uncapped achievement are labelled *provisional* wherever shown. |
| Export | Power BI Desktop: **File → Export → Export to PDF** (current page or all pages). Use **View → Fit to width** before exporting. |

## 2. Report specifications

| # | Report | Source page(s) | Selections before export | Must contain | Audience / cadence |
|---|---|---|---|---|---|
| 1 | **Executive HSSE Performance Summary** | Executive Overview | Week; Operation Area = all | Executive signal; 8 KPI tiles with context; status mix; trend; area scorecard; priority projects; recommendations | HSSE Director, weekly leadership review |
| 2 | **Operation Area Performance Report** | Operation Area Performance | Week; Focus area = the area under review | Area scorecard (all areas); comparison bars; trends; the focus area's departments, KPI groups and projects; drill-down matrix (expand to the level discussed) | Operation Area meetings, weekly |
| 3 | **Individual Consultant Performance Report** | Consultant Performance Intelligence (frozen; used as is) | Week; **Consultant = one person** | Profile (person and company separated); portfolio performance A–E, explicitly *not a personal rating*; reporting assurance F (the consultant's own duty); corrective actions; *Accountability Framework — Governance Pending* | Consultant performance reviews |
| 4 | **Project & Contractor Performance Report** | Project & Contractor Performance (drill-through) | Week; **one project** (drill through from any page, or use the Project slicer) | Project in focus; profile (contractor = company, consultant = person); health; KPI-group diagnostics; recurrence; history; priority deviations; follow-up | Project review / escalation |
| 5 | **Risk and Exception Report** | Risk & Exceptions | Week; optional consultant / area / project | Disclaimer (KPI exceptions, not assessed enterprise risks); situation; recurrence; concentration; attention queue (longest streak first); actions | Management escalation |
| 6 | **Reporting Assurance Summary** | Model Assurance (author page) **+** Consultant page section F **+** KPI Governance & Readiness | Week | Source health; completeness and coverage; entity integrity; QA gates; pending governance decisions; data-state labels ("Source Not Connected" and so on) | HSSE Director / data owners, monthly |

## 3. Report 3: individual consultant (detail)

1. Select the consultant in the **Consultant** slicer. The comparison table intentionally still shows all consultants, sorted by name and **not ranked**.
2. Export the page. The PDF carries the person's name, their company as supplementary information, assigned projects and the reporting week.
3. Read the page in two parts:
   - **Portfolio performance (A–E):** results of the assigned projects, driven largely by contractors and project management.
   - **Consultant accountability (F + G):** reporting completeness, evidence and follow-up. No score is calculated.
4. Attach `DESIGN_SYSTEM_GUIDELINES.md` §5 (colour meaning) the first time this report is circulated.

## 4. Why the interactive pages are not forced into A4

The pages are 1280 px wide and 1300–1720 px tall (FitToWidth), designed for analysis with scrolling. Squeezing them into A4 portrait would shrink 9 pt text below readability. The PDF of a tall page is a tall page.

That is acceptable for on-screen distribution (Teams, email). It is **not** suitable for print. For printed packs, use section 8.

## 5. Consistency between reports

Every report reads the same governed measures with the same week-pinning pattern. "Achievement (KPI-weighted)" for the same week and filters must be equal on reports 1, 3 and 4. This is checklist item PF-2.

## 6. Data and governance caveats printed on every report

- the provenance banner;
- "provisional" labels;
- "Not Rated" and missing values shown as grey data states;
- the mandatory KPI framework not loaded (KPI Governance & Readiness banner);
- no consultant score.

## 7. Distribution

PDF exports may contain DEMO data. Do not circulate them outside the review audience until the source is confirmed as production (Model Assurance §1 = OK and Demo_Flag cleared).

## 8. Future printable layer (evaluated, NOT implemented)

| Option | Fit | Dependency |
|---|---|---|
| **Paginated report (RDL)** in Power BI Report Builder, A4 landscape, one per report above, built on this semantic model | Best for fixed-format packs, repeating headers, page numbers | Report Builder (Windows); Power BI Pro / PPU / Fabric capacity to publish; a separate build and validation cycle |
| Dedicated 16:9 "print" pages in this PBIP | Simple | Adds pages: rejected for now (the brief says no unnecessary pages) |

An RDL report was **not** created and is **not** claimed. It is listed as backlog B-19.
