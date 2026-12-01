# Consultant Performance Intelligence — PBIP Additive Release

## Scope
A new native PBIR report page was added to the existing Power BI Project. The six original page definitions and the existing semantic model measures remain unchanged.

## Page contents
- Consultant selection: `FactKPI[Consultant_Name]` (person, not employer)
- Operation Area and Week slicers
- Consultant / portfolio identity table
- Current Week Achievement, On Target Rate, Critical Rate, Projects Requiring Attention and Achievement Change cards
- Weekly trend, consultant comparison, project portfolio details and corrective action monitoring

## Important interpretation
This page measures **project portfolio performance under a consultant**, not an approved personal consultant score. Do not interpret low contractor/project performance as individual fault. The new page intentionally does not fabricate submission/evidence completion rates: the Excel W39 package is not yet modeled as an authoritative submission/evidence fact table in this PBIP semantic model.

## Open and validate
1. Extract all files preserving folders.
2. Open `PDC KPI Dashboard.pbip` in current Power BI Desktop.
3. Refresh data with the original source permissions and verify page loads and slicers behave correctly.
4. Validate 20 consultant identities only if the production data really has 20; the linked FactKPI data governs the actual list.
5. Inspect comparison chart, project table and action table filter interactions and adjust as needed.
6. Save using Power BI Desktop and confirm no report-schema upgrade errors.

## Limitations
JSON/semantic source references were statically validated, but Power BI Desktop engine/runtime was unavailable. No live DAX evaluation, Desktop rendering, or refresh was performed. The existing model's imported data and external source connections were not independently reconciled to the separate W39 workbook package.
