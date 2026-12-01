# PDC HSSE Control Tower — Power BI Project, Release v2.2 (Consultant Performance Intelligence)

A native **Power BI Project (PBIP: PBIR report + TMDL semantic model)**. It continues from the v2.1 REISSUED 2026-12-01 package. The unmodified baseline is git commit `154140b`.

> **Validation status: static only.** All structural, reference, layout and regression checks pass: 21 PASS · 0 FAIL. The 14 runtime and data-reconciliation tests are **NOT TESTED**, because Power BI Desktop and the source workbooks were not available.
>
> **The dataset is DEMO / synthetic.** Do not present it as actual performance.

## Open

1. Extract the release zip, keeping the folder structure. Open `PDC KPI Dashboard.pbip` in a current version of Power BI Desktop.
2. Set the parameters `FilePath_Fact_Data`, `FilePath_KPI_Master` and `FilePath_KPI_Governance` to your source locations, then **Refresh**. The 3 new tables need a refresh; the existing tables load from `cache.abf` until you refresh.
3. *Optional* governed sources, located relative to the folder of `FilePath_Fact_Data`. Templates are in `docs/templates/`.
   - `Consultants\**\Submission_Register.csv`. Without it, the reporting-assurance cards show "Source Not Connected".
   - `Master\Consultant_Master.csv`. Without it, the consultant company shows "Not provided in source".
4. Follow the runtime acceptance script in `docs/04_QA_Report.md`.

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
