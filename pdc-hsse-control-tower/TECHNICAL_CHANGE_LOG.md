# TECHNICAL_CHANGE_LOG: V2.4 Executive Design Perfection

**Base:** V2.3 Executive Experience Upgrade, commit `42abcf1`.
**Approved-baseline checkpoint:** commit `47a3dbb` (local tag `cpi-approved-v2.2`).
**Full history:** `docs/02_Technical_Change_Log.md`.

## Consultant Performance Intelligence: NOT modified

* **Investigation (owner-confirmed):** the approved version is v2.2 (sections A–G). It was byte-identical in every commit and release, so restoration was a **verified re-baseline**. See `CONSULTANT_RESTORATION_REPORT.md`.
* **New baseline and gate:**
  - `CONSULTANT_APPROVED_BASELINE.json` fingerprints 60 visuals × 11 attributes and 61 files.
  - `tools/qa/consultant_baseline.py` checks it.
  - `tools/build_release.py` **refuses to package** on any difference. Proven with 1 px and 1 pt negative tests.
* **Text-visibility fixes:** deferred by your decision ("verify first"). 22 static predictions are listed for Desktop inspection.

## Semantic model (additive only; no existing measure, relationship, Power Query or source change)

| Object | Change |
|---|---|
| `ExecFocusPrompt` (new, disconnected calculated table) | 6 recommendation topics, so prompts render in a wrapping table |
| `[Focus Prompt]` (new measure) | One analytical recommendation per topic; blank hides the row. Restates measured facts; **not** recorded decisions or policy. |
| Existing 176 measures | Unchanged. Protection check: 0 changed. |

## Report pages (all except the frozen page)

| Page | Change |
|---|---|
| All six | **Page-navigator visual removed** (its buttons truncate "Consultant Performance Intelligence"). Banner row uses the **approved geometry** (y 76, h 46, note 620 + provenance 632). First section at y = 126. Section rhythm is 8 px; card gap 4 px; panel gap 8 px; margins 12 / 1268. Header subtitle ends with **"Release V2.4"**. |
| Executive Overview | Headline on its own full-width row (10 pt). Primary tiles 4 × 2 at 311 px, so context lines fit. Recommendations moved from a one-line card to a wrapping table. |
| Operation Area Performance | Slicer header "Focus area" (was predicted to truncate). Equal 4-bar comparison row. COA preset and NoFilter scope kept. |
| Project & Contractor Performance | Header slicers aligned to y = 8 (position only). Profile 2 × 3 equal cards at 416 px. Health row 6 equal cards; the text trend card was replaced by trend colour on the like-for-like card. Drill-through and Back are unchanged. |
| Risk & Exceptions | Header slicers aligned to y = 8 (position only). Approved banner. Equal rows and grids. |
| KPI Governance & Readiness | Approved banner, with the mandatory-framework warning shortened (meaning preserved). Equal governance-card row. |
| Model Assurance (hidden) | Approved banner. Integrity grid 6 × 3 and QA-gate grid 5 × 2 on the 4 px gap. All check cards and bindings kept. |

## Tooling and deliverables

* **New tools:**
  - `tools/design_system.py` → `DESIGN_SYSTEM.json`, with tokens measured from the approved page.
  - `tools/build_pages_v24.py` (token-driven page builder with a frozen-page write guard).
  - `tools/qa/visual_audit.py` → `VISUAL_GEOMETRY_AUDIT.json` (geometry and static text fit).
  - `tools/qa/page_qa_report.py` → `PAGE_BY_PAGE_VISUAL_QA.md`.
  - `tools/qa/consultant_baseline.py` (baseline and release gate).
* **Documents:** `DESIGN_SYSTEM_GUIDELINES.md`, `CONSULTANT_RESTORATION_REPORT.md`, `EXECUTIVE_REPORTING_SPECIFICATION.md`, `PDF_EXPORT_ACCEPTANCE_CHECKLIST.md`, `POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md` (replaces `DESKTOP_ACCEPTANCE_CHECKLIST.md`), `PRESENTATION_NOTES_AR.md`.

## Static results at release

| Check | Result |
|---|---|
| Consultant gate | PASS (0 issues) |
| Geometry | PASS on all 7 pages |
| Predicted truncations (editable pages) | 0. The frozen page has 22, pending your Desktop inspection. |
| Schema | 0 failures |
| References | 0 broken (177 measures) |
| Portability | PASS (`pDataRoot` unchanged) |
| Formatting properties | 1 unconfirmed: the pre-existing Back-button icon |

**Pending Power BI Desktop validation:** rendered text and ellipses, chart rendering, dynamic text, PDF export, interactions, refresh.
