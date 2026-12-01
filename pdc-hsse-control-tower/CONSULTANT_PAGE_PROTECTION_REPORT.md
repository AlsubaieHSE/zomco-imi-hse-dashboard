# CONSULTANT_PAGE_PROTECTION_REPORT

**Frozen page:** Consultant Performance Intelligence, folder `pages/a91c7e26b53d405fb183`. Approved baseline: git `be7db49` (v2.3 portable).

**Result: PASS - the page is untouched, directly and indirectly**

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Page folder byte-for-byte identical (SHA-256, every file) | **PASS** | 61 baseline files, 61 current; changed=none; added=none |
| 2 | All visual X / Y / width / height / z unchanged | **PASS** | 60 visuals compared; moved/resized=none |
| 3 | 49 measures bound by the page unchanged (expression, format, folder) | **PASS** | 49 bound measures checked |
| 4 | No pre-existing measure changed (protects measures the bound ones call) | **PASS** | 129 pre-existing measures compared; changed=none; new measures added since baseline=47 (additive, unreferenced by the page) |
| 5 | Tables used by the page unchanged (columns, partitions, Power Query) | **PASS** | 11 tables vs be7db49: AccountabilityFramework, DimConsultant, DimKPI, DimOperationArea, DimProject, DimStatus, DimWeek, FactKPI, Fact_ConsultantSubmission, ReportConfig, ReportingWeek; modified=none |
| 6 | Relationships unchanged | **PASS** | PDC_KPI_Dashboard.SemanticModel/definition/relationships.tmdl vs be7db49 |
| 7 | Power Query expressions / pDataRoot unchanged | **PASS** | PDC_KPI_Dashboard.SemanticModel/definition/expressions.tmdl vs be7db49 |
| 8 | Report-level settings unchanged | **PASS** | PDC_KPI_Dashboard.Report/definition/report.json vs be7db49 |
| 9 | Theme unchanged | **PASS** | PDC_KPI_Dashboard.Report/StaticResources/SharedResources/BaseThemes/CY26SU02.json vs be7db49 |
| 10 | Report -> model binding unchanged | **PASS** | PDC_KPI_Dashboard.Report/definition.pbir vs be7db49 |
| 11 | Page still present at the same position in page order | **PASS** | index 2 of 7 |
| 12 | No other page binds or retargets the frozen page | **PASS** | page.json files referencing it: none (page navigators list it by default - read-only) |

## Method

* Baseline captured BEFORE any edit: `docs/protection/consultant_page_baseline.sha256` (61 files) and `docs/protection/consultant_page_dependency_baseline.json` (60 visual positions, 49 bound measures, 21 bound columns, all measure expression hashes, shared report files).
* The page builder for this release (`tools/build_exec_pages.py`) refuses any write or delete whose path contains the frozen page id; the older CPI builder (`tools/build_cpi_page.py`) was imported for its factories only and never executed.
* No global theme, report setting, relationship, Power Query or existing measure was changed; new measures are additive and the frozen page does not bind them.

## Indirect effects that a hash cannot rule out (and how they were handled)

| Possible indirect effect | Status |
|---|---|
| Measure behaviour change | None: every pre-existing measure expression is hash-identical. |
| Filter propagation change | None: relationships and all tables used by the page are byte-identical to the approved state. |
| Theme / visual defaults | None: theme and report.json byte-identical. |
| Cross-page context | Other pages' slicers are not synced to this page (no sync groups exist). Page navigator buttons on other pages can OPEN this page; they do not alter it. |
| Report opens on another page | `pages.json` activePageName now = Executive Overview (landing page). The frozen page's order position is unchanged. |
| Static clipping advisories on the frozen page | 3 heuristic advisories (2 long footnotes in 30 px, 1 long card label) existed before this release and were NOT touched, by rule. |

Runtime confirmation (open the page in Desktop and compare with your approved screenshot) is item DT-02 of the Desktop Acceptance Checklist.
