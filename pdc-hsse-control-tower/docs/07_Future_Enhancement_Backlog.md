# 07 · Future Enhancement Backlog

**Types used below:**
- **REQUIRED DEPENDENCY:** blocks a stated requirement until a source, an approval or a tool exists.
- **OPTIONAL:** an improvement.

| ID | Item | Type | Blocked by / dependency | Owner (suggested) |
|---|---|---|---|---|
| B-01 | Move sources from `C:\Users\…\Downloads` to SharePoint or a Fabric Lakehouse (Dataflow Gen2 or notebook writing the `Data_Export` and `Submission_Register` schemas). Schedule refresh. | REQUIRED for production | Platform decision; gateway or Fabric capacity | BI platform owner |
| B-02 | Produce `Submission_Register.csv` from the 20 consultant workbooks: workbook received, required and completed inputs, evidence references, local validation status, submission timestamp. | REQUIRED (Section F, items 5–9) | Week 39 workbooks were not supplied. The extractor must be built against the real workbook layout (Portfolio Summary, Data_Export, KPI mapping, evidence fields). | P&TS data steward |
| B-03 | Provide `Master\Consultant_Master.csv` (authoritative person ↔ company ↔ verification). | REQUIRED (company display, identity verification) | Authoritative personnel / contract source | HSSE / Contracts |
| B-04 | Reconcile against the baseline: 99 Contract_No, 20 consultants, 12 contractors, 4 areas; W39 audit (12,177 / 8,514 / 8,116 / 27 ready / 0 evidence). | REQUIRED (QA D01–D02) | Source files plus one Desktop refresh; Model Assurance section D supplies the counts | QA |
| B-05 | Decide the **achievement cap** for higher-is-better KPIs (uncapped today) and the **portfolio aggregation rule** (KPI- vs project-weighted). | REQUIRED before official use | HSSE KPI governance approval | KPI governance board |
| B-06 | Contractor master with stable `Contractor_ID` and a `DimContractor` dimension. | REQUIRED for contractor accountability | Contracts register | Contracts |
| B-07 | Case- and whitespace-normalise keys at ingestion, or reject non-conforming IDs. | OPTIONAL (hardening) | — | BI developer |
| B-08 | Approve the **Consultant Accountability Framework**: dimensions, weights, measurement definitions, evidence requirements, attribution rules (consultant vs contractor vs project), exclusions, approval authority, review and appeal. Only then add a score measure. | REQUIRED before any score | Governance approval | Corporate HSSE Director |
| B-09 | Governed submission cut-off and timestamp capture, so that *Late Submissions* becomes measurable. | REQUIRED (late-submission KPI) | Process decision plus workbook/portal change | P&TS |
| B-10 | Disable auto date/time; introduce one governed `DimDate` / week dimension; remove the 5 `LocalDateTable_*` tables. | OPTIONAL (performance and maintainability) | Desktop session to re-bind date hierarchies | BI developer |
| B-11 | Mandatory KPI page (34 KPIs: lagging/leading, readiness 11/4/4/15) with suppression of non-governed proxies. | REQUIRED (mandatory KPI governance view) | KPI master and readiness register not supplied (QA D03) | KPI governance |
| B-12 | Review `Green/Amber/Red Assessments` and `Green Rate`. They test labels the source does not use (H-10). Deprecate or redefine. | OPTIONAL (clean-up) | Owner approval to change an existing measure | BI developer |
| B-13 | Governed corrective-action lifecycle (`Action_Status_Key`) with closure dates, to enable overdue and verified-closure KPIs. | REQUIRED (accountability dimension 4) | Source change | P&TS |
| B-14 | Remove or retire the hidden scratch page "Page 1" (it has overlapping visuals and a Week2 preset). | OPTIONAL | Owner confirmation | BI developer |
| B-15 | Row-level security: a consultant sees only their own portfolio; Operation Area leads see their area. | OPTIONAL (recommended before wider sharing) | Identity mapping (B-03) | BI platform owner |
| B-16 | Tooltip page for the portfolio table: KPI-level breakdown of the selected project. | OPTIONAL (UX) | — | BI developer |
| B-17 | Run Best Practice Analyzer (Tabular Editor) and Performance Analyzer in Desktop; tune the like-for-like measures if the full data volume needs it. | OPTIONAL | Desktop / Tabular Editor | BI developer |
| B-18 | CI: run `tools/qa/run_all.sh` on every commit (e.g. a GitHub Action). | OPTIONAL | — | BI developer |
