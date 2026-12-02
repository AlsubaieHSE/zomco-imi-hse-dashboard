# PDC HSSE Control Tower — Power BI Project, V2.4.1 Entity Master Normalization

> **Open:** `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` from `PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization.zip`. **Refresh is mandatory** (no saved data is shipped).
>
> * **One objective:** every entity name now comes from the governed entity master `Data\master\` (Power Query only). Consultants: the owner-approved person names (CNS-01 … CNS-20). Contractors: fictional names, marked "(fictional)". Projects: illustrative power-sector names bound to the 99 Contract_No at refresh. Departments: full labels. Area codes are unchanged.
> * **Zero design change:** before/after fingerprint of all 7 pages and 269 visuals is identical; the only report-file change removes a stale saved slicer selection on a placeholder project (`VISUAL_GEOMETRY_REGRESSION_REPORT.md`). Measures, relationships and existing columns are unchanged.
> * **Deliverables:** `ENTITY_MAPPING_BEFORE_AFTER.md`, `FULL_PROJECT_MASTER.md`, `DATA_INTEGRITY_RECONCILIATION_REPORT.md`, `SOURCE_CONFIGURATION_GUIDE.md`, `TECHNICAL_CHANGE_LOG.md`; masters in `entity_master/` (repository) = `Data\master\` (release).
> * Static validation only. Refresh and the built-in reconciliation (`Entity_Normalization_Check`) are **NOT TESTED** until run in Power BI Desktop.

## Previous: V2.4 Executive Design Perfection

> **Open:** `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` from `PDC HSSE Control Tower V2.4 - Executive Design Perfection.zip`. The other pages show **"Release V2.4"** in their header subtitle.
>
> * **Consultant Performance Intelligence:** approved v2.2, verified unchanged; packaging is blocked if it changes (`CONSULTANT_RESTORATION_REPORT.md`).
> * **Design system:** `DESIGN_SYSTEM.json`, `DESIGN_SYSTEM_GUIDELINES.md`.
> * **QA:** `VISUAL_GEOMETRY_AUDIT.json`, `PAGE_BY_PAGE_VISUAL_QA.md`, `POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md`, `PDF_EXPORT_ACCEPTANCE_CHECKLIST.md`.
> * **Changes:** `TECHNICAL_CHANGE_LOG.md`.
> * Static validation only; this release has not been runtime-tested.

## Previous: V2.3 Executive Experience Upgrade

> **Open:** `Project\PDC KPI Dashboard.pbip` (inside the release ZIP, after extracting to `C:\`). Setup: `README_SETUP.md`. Test: `DESKTOP_ACCEPTANCE_CHECKLIST.md`.
>
> **This release:**
> - Five pages are redesigned (Executive, Regional, Project, Risk, Model Assurance).
> - Hidden "Page 1" has become *KPI Governance & Readiness*.
> - **Consultant Performance Intelligence is frozen and byte-identical** (`CONSULTANT_PAGE_PROTECTION_REPORT.md`).
> - Page-by-page detail: `docs/08_Page_Design_Improvement_Report.md`.
> - Validation is static only; it has not been runtime-tested.

## Previous: v2.3 (portable corrective release)

> **v2.3 = portability fix on top of v2.2.**
> - All source paths now derive from **one parameter, `pDataRoot`** (default `C:\PDC_HSSE\Data`). The three hard-coded `C:\Users\af240\Downloads\…` paths are gone.
> - A `Source_Health` query reports any missing file, sheet or column before you refresh.
> - The release ZIP is built by `tools/build_release.py` as one top folder `PDC_HSSE\`.
> - Install steps are in **`README_SETUP.md`**. Sources are listed in **`SOURCE_MANIFEST.md`**. Validation status is in **`QA_REPORT.md`**.
>
> The dashboard itself is unchanged from v2.2.

A native **Power BI Project (PBIP: PBIR report + TMDL semantic model)**. It continues from the v2.1 REISSUED 2026-12-01 package. The unmodified baseline is git commit `154140b`.

> **Validation status: static only.** All structural, reference, layout and regression checks pass: 21 PASS · 0 FAIL. The 14 runtime and data-reconciliation tests are **NOT TESTED**, because Power BI Desktop and the source workbooks were not available.
>
> **The dataset is DEMO / synthetic.** Do not present it as actual performance.

## Open

See **`README_SETUP.md`**: extract the ZIP to `C:\` → open `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` → set `pDataRoot` (Home → Transform data → Edit parameters) → check `Source_Health` → Refresh.

## What changed in v2.2

- **Consultant Performance Intelligence** has been rebuilt into sections A–G:
  - A: Profile
  - B: Portfolio performance
  - C: Comparison (not ranked)
  - D: Project portfolio, with drill-through
  - E: Weekly intelligence, using a like-for-like change
  - F: Reporting assurance, with explicit data states
  - G: Corrective actions and the *Governance Pending* accountability framework

  No individual consultant score is calculated.
- **Model:**
  - New `DimConsultant`, keyed on the person's ID.
  - `DimProject` hardened so a duplicate `Contract_No` can no longer break refresh.
  - Governed `Fact_ConsultantSubmission` contract.
  - 70 new measures. All 58 existing measures are unchanged.
- **Fixes:**
  - Drill-through to Project & Contractor Performance, with a Back button.
  - Week selection harmonised to Week39 across the visible pages.
  - Stale EOA preset removed.
  - Executive Overview card overlap repaired.

## Contents

| Path | Purpose |
|---|---|
| `PDC KPI Dashboard.pbip`, `PDC_KPI_Dashboard.Report/`, `PDC_KPI_Dashboard.SemanticModel/` | The Power BI Project |
| `docs/01_Health_Check_and_Diagnosis.md` | Phase 1–2 findings, H-01 to H-18 |
| `docs/02_Technical_Change_Log.md` | Files, measures, relationships, visuals, repaired defects, limitations |
| `docs/03_Semantic_Model.md` | Architecture, relationships, grain, filtering, aggregation, assurance contracts |
| `docs/04_QA_Report.md` and `docs/qa/*.json` | PASS / FAIL / NOT TESTED matrix with evidence; machine-readable results |
| `docs/05_Executive_User_Guide.md` | How management navigates and interprets the page |
| `docs/06_Presentation_Notes_AR.md` | Arabic presentation notes (English technical terms) |
| `docs/07_Future_Enhancement_Backlog.md` | Blocked dependencies and optional improvements |
| `docs/A1_Measure_Catalogue.md` | All 70 new measures, with numerator, denominator and data-state rule |
| `docs/assets/cpi_page_wireframe.png` | Layout wireframe drawn from the PBIR coordinates. **Not a Power BI render.** |
| `tools/cpi_measures.py`, `tools/build_cpi_page.py` | Reproducible generators for the measure layer and the report changes |
| `tools/qa/run_all.sh` | Re-runs every static check: `tools/qa/run_all.sh <v2.1 baseline folder>` |

## Acceptance criteria (prompt §15)

| # | Criterion | Status |
|---|---|---|
| 1 | Existing project structure preserved | **Met.** Statically verified (R01–R04). |
| 2 | CPI page integrated in the native report | **Met** (static) |
| 3 | Uses existing semantic definitions or clearly identified new governed measures | **Met.** Every new measure is documented. |
| 4 | Consultant names refer to individual people | **Met** by model design (`DimConsultant`). The names themselves are unverified DEMO values. |
| 5 | Company separate from consultant identity | **Met** |
| 6 | Consultant filtering propagates correctly | Statically designed. **Runtime NOT TESTED** (F03). |
| 7 | Project-level drill-through functional | Binding is schema-valid. **Runtime NOT TESTED** (F06). |
| 8 | KPI calculations remain consistent | Existing measures are unchanged. Cross-page equality is **NOT TESTED** (F10). |
| 9 | Assurance metrics use valid source records and denominators | **Met** for the export metrics. The register is a contract, so its cards show "Source Not Connected". |
| 10 | Missing data not misclassified as failure | **Met** (R07) |
| 11 | No unsupported personal score | **Met** (R05) |
| 12 | Source and provenance clear | **Met.** Provenance banner; identity provenance columns. |
| 13 | No unrelated functionality broken | Statically verified (R04). **Runtime NOT TESTED.** |
| 14 | Opens in a supported Power BI environment | **NOT TESTED.** The blocker is that no Desktop is available. |
| 15 | Technical and executive documentation included | **Met** |
