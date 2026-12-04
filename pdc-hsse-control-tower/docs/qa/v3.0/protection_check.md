# CONSULTANT_PAGE_PROTECTION_REPORT

**Frozen page:** Consultant Performance Intelligence, folder `pages/a91c7e26b53d405fb183`. Approved baseline: git `be7db49` (v2.3 portable).

**Result: PASS - the page definition is untouched; its dependencies are unchanged or changed only by the authorised V2.4.1 additive entity normalization (the NAMES it shows now come from the governed entity master)**

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Page folder byte-for-byte identical (SHA-256, every file) | **PASS** | 61 baseline files, 61 current; changed=none; added=none |
| 2 | All visual X / Y / width / height / z unchanged | **PASS** | 60 visuals compared; moved/resized=none |
| 3 | 49 measures bound by the page unchanged (expression, format, folder) | **PASS** | 49 bound measures checked |
| 4 | No pre-existing measure changed (protects measures the bound ones call) | **PASS** | 129 pre-existing measures compared; changed=none; new measures added since baseline=48 (additive, unreferenced by the page) |
| 5 | Tables used by the page: unchanged, or (authorised V2.4.1 entity normalization) changed additively with every existing column byte-identical | **PASS** | 11 tables vs be7db49; byte-identical: 8; authorised additive: ['DimConsultant (+4 columns; V2.4.1 consultant names from consultants_master.csv)', 'DimProject (+17 columns; V2.4.1 project / contractor / department names from the entity master)', 'FactKPI (+5 columns; V2.4.1 reads FactData_Normalized (display names only; grain and values unchanged))']; violations: none |
| 6 | Power Query: pDataRoot / DataRoot and every query the page relies on unchanged; differences limited to the authorised entity-master queries | **PASS** | 14 expressions at be7db49, 33 now; differing: 22 (all authorised: True); unauthorised: none; pDataRoot/DataRoot identical: True |
| 7 | Relationships unchanged | **PASS** | PDC_KPI_Dashboard.SemanticModel/definition/relationships.tmdl vs be7db49 |
| 8 | Report-level settings unchanged | **PASS** | PDC_KPI_Dashboard.Report/definition/report.json vs be7db49 |
| 9 | Theme unchanged | **PASS** | PDC_KPI_Dashboard.Report/StaticResources/SharedResources/BaseThemes/CY26SU02.json vs be7db49 |
| 10 | Report -> model binding unchanged | **PASS** | PDC_KPI_Dashboard.Report/definition.pbir vs be7db49 |
| 11 | Page still present at the same position in page order | **PASS** | index 2 of 7 |
| 12 | No other page binds or retargets the frozen page | **PASS** | page.json files referencing it: none (page navigators list it by default - read-only) |

## Method

* Baseline captured BEFORE any edit: `docs/protection/consultant_page_baseline.sha256` (61 files) and `docs/protection/consultant_page_dependency_baseline.json` (60 visual positions, 49 bound measures, 21 bound columns, all measure expression hashes, shared report files).
* The page builder for this release (`tools/build_exec_pages.py`) refuses any write or delete whose path contains the frozen page id; the older CPI builder (`tools/build_cpi_page.py`) was imported for its factories only and never executed.
* No global theme, report setting, relationship or existing measure was changed; new measures are additive and the frozen page does not bind them.
* **V2.4.1 (owner-authorised, data level):** consultant / project / contractor / department NAMES now come from the governed entity master (Power Query only). The page definition, its bindings, its measures and its geometry are unchanged; only the displayed names differ after refresh.

## Indirect effects that a hash cannot rule out (and how they were handled)

| Possible indirect effect | Status |
|---|---|
| Measure behaviour change | None: every pre-existing measure expression is hash-identical. |
| Filter propagation change | None: relationships and keys (Consultant_ID, Contract_No, Operating_Area, Week_Key) unchanged; authorised tables changed additively only (every existing column byte-identical). |
| Displayed names | CHANGED BY AUTHORISATION (V2.4.1): governed names replace the exported placeholders (e.g. CNS-01 shows Faisal Ahmed Al-Qahtani). Longer names were assessed by the text-fit audit; rendered fit is a Desktop check. |
| Theme / visual defaults | None: theme and report.json byte-identical. |
| Cross-page context | Other pages' slicers are not synced to this page (no sync groups exist). Page navigator buttons on other pages can OPEN this page; they do not alter it. |
| Report opens on another page | `pages.json` activePageName now = Executive Overview (landing page). The frozen page's order position is unchanged. |
| Static clipping advisories on the frozen page | 3 heuristic advisories (2 long footnotes in 30 px, 1 long card label) existed before this release and were NOT touched, by rule. |

Runtime confirmation (open the page in Desktop and compare with your approved screenshot) is item DT-02 of the Desktop Acceptance Checklist.
