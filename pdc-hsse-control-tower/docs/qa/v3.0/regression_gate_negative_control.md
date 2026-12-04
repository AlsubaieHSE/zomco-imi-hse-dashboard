# Regression gate - negative control

Purpose: prove the V3.0 regression gate (`tools/qa/v30_regression.py`) detects changes, not only that it passes.

Method: a throw-away copy of the repository (outside the project, deleted afterwards) received three planted changes; the gate was run on the copy against the same V2.4.1 baseline (git 1d29145). The real project was never edited.

| Planted change (copy only) | Expected to be caught by |
|---|---|
| Executive Overview visual `2af2721ea869ffebdfc3`: x moved by 1 px | R01 bytes, R03 geometry, R04 report files, R15 structure, R17 geometry audit |
| Measure `KPI Assessments`: expression changed (`+ 0` appended) | R01 bytes, R05 measures, R10 CPI dependencies, R15 structure |
| Frozen Consultant page visual `c1b2c3d4e5f6a7b80001`: one trailing newline added (JSON content unchanged) | R01 bytes, R04 report files, R09 CPI gate, R10 CPI protection |

Result on the copy: **FAIL** (exit code 1) - 8 checks failed:

| # | Check | Result | Evidence (truncated) |
|---|---|---|---|
| R01 | Power BI project byte-identical to the V2.4.1 baseline (.pbip, report, semantic model) | **FAIL** | 314 baseline files vs 314 current (local-only .pbi/localSettings.json and .pbi/cache.abf excluded); changed: ['PDC_KPI_Dashboard.Report/definition/pages/845358614650a1624700/visuals/2af2721ea869ffebdfc3/visual.json', 'PD |
| R03 | Visual geometry identical on ALL pages (x, y, width, height, z, tab order, type; page canvas) | **FAIL** | 7 pages, 269 visuals compared; differences: ['Executive Overview/2af2721ea869ffebdfc3: x 642.0 -> 643.0'] |
| R04 | Report files: only the documented, authorised files changed | **FAIL** | 281 files compared; changed: ['PDC_KPI_Dashboard.Report/definition/pages/845358614650a1624700/visuals/2af2721ea869ffebdfc3/visual.json', 'PDC_KPI_Dashboard.Report/definition/pages/a91c7e26b53d405fb183/visuals/c1b2c3d4e5f |
| R05 | All existing measures unchanged (expression, format, folder) | **FAIL** | 177 measures compared; changed: ['KPI Assessments']; added: none |
| R09 | Consultant Performance Intelligence = approved baseline (every visual x 11 attributes, every file) | **FAIL** | CONSULTANT GATE FAIL (1 issue(s)) - see consultant_gate.md |
| R10 | Consultant page dependency protection (measures, tables, Power Query, relationships, theme, report settings, page order) | **FAIL** | 9/12 sub-checks PASS - see protection_check.md |
| R15 | Structural regression vs V2.4.1 (measures, relationships, tables, pages, visuals) | **FAIL** | measures 177 -> 177; relationships 16 -> 16; tables modified ['Measure.tmdl']; visuals unchanged 268, changed 1, added 0 |
| R17 | Geometry audit PASS on all pages; 0 predicted truncations on editable pages | **FAIL** | geometry failures: ['Executive Overview']; editable pages with predicted truncations: none; identical to the V2.4.1 audit record: False |

Every planted change was detected by every check expected to catch it. The same gate on the untouched project returns PASS (see `POWERBI_REGRESSION_REPORT_V3.0.md`).
