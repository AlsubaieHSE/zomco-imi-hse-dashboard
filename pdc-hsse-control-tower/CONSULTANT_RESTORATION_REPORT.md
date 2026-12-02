# CONSULTANT_RESTORATION_REPORT: V2.4

## 1. Finding: what changed, and where

I inspected the git history, every release ZIP and the original upload.

| Source | Consultant page folder | Fingerprint (61 files) |
|---|---|---|
| v2.1 upload (`…V2_1_…REISSUED…zip`) | 16 files: 15 visuals, 1280 × 720 single screen | `3012312a61f3` |
| Git `e034f3d` (v2.2) → `9fd64ee` → `5a03027` → `32a5507` → `48fa0d6` → `be7db49` → `42abcf1` | identical in every commit (git tree `28bc0272`) | `6d4b25a4b7a9` |
| `PDC_PowerBI_V2_2_Consultant_Performance_2026-12-01.zip` | identical | `6d4b25a4b7a9` |
| `PDC_PowerBI_V2_3_Portable_2026-12-01.zip` | identical | `6d4b25a4b7a9` |
| `PDC HSSE Control Tower V2.3 - Executive Experience Upgrade.zip` | identical | `6d4b25a4b7a9` |
| Remote branches | no commits from outside this session | — |

**Conclusion.** None of the released packages changed the approved page. Two facts point elsewhere:
- **The changed page came from another copy.** You confirmed that the changed page you saw was opened from the `PDC_KPI_Dashboard_1` copy on the laptop (your upload was named `PDC_KPI_Dashboard_1.pbip`). That copy is not one of these packages.
- **Two of your examples don't exist in any version I produced.** The truncated labels "Corrective Action Monit…" and "Reporting Compliance Sta…" are not in any version.

"Consultant Perform…" most likely came from the **page-navigator buttons** added on the other pages in V2.3. They truncate long page names, and V2.4 removes them.

## 2. Version identification (owner-confirmed)

I presented both candidates (wireframes of v2.1 and v2.2) before acting. You confirmed **v2.2, sections A–G**, as the approved version. No v2.1 content was restored.

## 3. Restoration performed

| Step | Result |
|---|---|
| Recover the approved definitions | Not required. The repository already holds the approved version byte-for-byte; restoration is a **verified re-baseline**, not a rebuild. |
| Geometry manifest | `CONSULTANT_APPROVED_BASELINE.json`: 60 visuals, each with type, X, Y, width, height, z, tab order, plus SHA-256 of formatting, bindings, filters, full definition and file bytes; 61 files. |
| Git checkpoint | Commit `47a3dbb` "Checkpoint: approved Consultant Performance Intelligence baseline", with local tag `cpi-approved-v2.2`. |
| Protection | `tools/qa/consultant_baseline.py verify` is a **release gate** in `tools/build_release.py`. Any difference blocks packaging. |
| Gate proven | Changing one card's font size, or one card's width by 1 px, in throwaway copies caused FAIL and *RELEASE BLOCKED*, with no ZIP produced. |
| Final state | V2.4 gate result: **PASS**, 0 issues (`docs/qa/consultant_gate.md`). |

## 4. Text-visibility corrections: deferred by your decision

The static check predicts **22 places** where long text could truncate on the approved page. Examples:
- the section-F data-state cards ("Source Not Connected", "Not Defined - Submission Cut-off Pending");
- "No comparable prior week" at 13 pt;
- long consultant or company names;
- the single-line Management Focus text.

Fully fixing them needs wider cards or shorter wording. You chose **"Verify first, no change"**. The full list, with the required and available pixel widths, is in `PAGE_BY_PAGE_VISUAL_QA.md` (Consultant section). It is also checklist section 2 of `POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md`.

Send back which items truly show "…" in Desktop, opened from **this** release's folder. I will then propose before/after geometry for your approval and re-baseline.

## 5. How to make sure you are looking at the approved page

* Open **only** `C:\PDC_HSSE\Project\PDC KPI Dashboard.pbip` from the V2.4 ZIP.
* Archive or delete older folders, including the one containing `PDC_KPI_Dashboard_1.pbip`, so the wrong copy can't be opened by mistake.
* Every other page now shows **"Release V2.4"** at the end of its header subtitle. The Consultant page is frozen, so it carries no stamp. If the other pages lack the stamp, you are in an older copy.
