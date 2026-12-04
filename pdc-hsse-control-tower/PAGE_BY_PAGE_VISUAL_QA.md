# PAGE_BY_PAGE_VISUAL_QA - V2.4 Executive Design Perfection

Result states: **PASS** (static, decisive), **FAIL**, **NOT TESTED**, **REQUIRES DESKTOP VALIDATION** (anything about rendered pixels, ellipses, chart drawing, dynamic text, interactions, PDF). Source: `VISUAL_GEOMETRY_AUDIT.json`, `tools/qa/visual_audit.py`.

## Executive Overview (`845358614650a1624700`)

**Final geometry:** canvas 1280x1558 FitToWidth, 44 visuals, section labels at y = 126, 446, 724, 984, 1310.

**Previous design defects**

* V2.3 page-navigator buttons truncate long page names (matches the reported 'Consultant Perform...')
* Headline, provenance and 8 context lines were long dynamic text in single-line card values (13 predicted truncations)
* Management Focus prompts concatenated into ONE card value (~2,450 px needed on one line)
* Banner/section rhythm differed from the approved page (nav strip, 44 px banner, sections from y=166)

**Corrective changes**

* Navigator removed (page tabs + drill-through + Back remain)
* Banner row = approved geometry (note 12-632, provenance 636-1268, 9 pt so the worst-case provenance text fits)
* Headline moved to a full-width row at 10 pt (fits ~170 characters)
* Primary tiles re-composed 4 x 2 (311 px wide) so every context line fits its worst case at 9 pt
* Recommendations rendered in a wrapping table (ExecFocusPrompt x [Focus Prompt]); empty topics disappear

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12.0, right=1268.0 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 13 rows consistent |
| Geometry | Section labels start at x=12, full content width | **PASS** | 5 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (72 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

## Operation Area Performance (`1d14f92274e72e0e1204`)

**Final geometry:** canvas 1280x1450 FitToWidth, 21 visuals, section labels at y = 126, 326, 566, 836, 1116.

**Previous design defects**

* Navigator truncation
* Slicer header 'Focus area (sections D-E)' predicted to truncate in 160 px
* Provenance card too narrow for its worst-case text

**Corrective changes**

* Navigator removed; banner explains the focus-area scope (slicer label shortened to 'Focus area')
* Approved banner geometry; sections from y=126 with 8 px rhythm; four comparison bars equal width (308 px), equal 8 px gaps
* Focus-area preset COA preserved (intentional), NoFilter on the 7 all-area comparison visuals

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12, right=1268.0 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 1 rows consistent |
| Geometry | Section labels start at x=12, full content width | **PASS** | 5 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (22 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

## Consultant Performance Intelligence (`a91c7e26b53d405fb183`)  - FROZEN (approved benchmark)

**Final geometry:** canvas 1280x1720 FitToWidth, 60 visuals, section labels at y = 126, 228, 420, 740, 1016, 1154, 1484.

**No change in V2.4** (byte-identical to `CONSULTANT_APPROVED_BASELINE.json`). Static text-fit predictions are listed below for Desktop inspection; fixes need your approval (geometry is frozen).

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12, right=1268 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 9 rows consistent; documented asymmetric: ['Profile row: name > company > id (identity hierarchy) - approved design'] |
| Geometry | Section labels start at x=12, full content width | **PASS** | 7 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (96 text elements, worst-case dynamic values) | **FAIL** | 22 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes | **PASS** | approved page = source of the scale |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

Predicted truncations (static estimate - inspect in Desktop):

* `c1b2c3d4e5f6a7b80002` slicer header 10pt (single line): "Operation Area" - ~102 of 102 px
* `c1b2c3d4e5f6a7b80004` slicer header 10pt (single line): "Reporting Week" - ~102 of 100 px
* `c8e7d4f6a2b903c1d057` textbox (wraps): "Sections A-E show the performance of PROJECTS assigned to the consultant - not a personal " - 4 line(s) need ~58 px of 46 px
* `cpi22000000000000a01` card value [Consultant Display Name] 13pt: "Abdulrahman Mohammed Al-Shehri" - needs ~285 px on ONE line, 184 px available
* `cpi22000000000000a02` card value [Consultant Company Display] 11pt: "Example Engineering Consultants Company" - needs ~314 px on ONE line, 144 px available
* `cpi22000000000000a06` card value [Operation Areas Covered] 12pt: "COA, EOA, SOA, WOA" - needs ~158 px on ONE line, 114 px available
* `cpi22000000000000a08` card value [Reporting Week Display] 13pt: "Week key 202639" - needs ~142 px on ONE line, 94 px available
* `cpi22000000000000a09` card value [Portfolio Reporting Status] 11pt: "All reporting; 1,234 values missing" - needs ~282 px on ONE line, 198 px available
* `cpi22000000000000b11` card label 9pt (wraps): "Portfolio achievement (project-weighted, provisional)" - needs 3 line(s), ~2 available
* `cpi22000000000000b19` card value [Performance Trend] 13pt: "No comparable prior week" - needs ~228 px on ONE line, 120 px available
* `cpi22000000000000e02` card label 8pt (wraps): "Raw change (pp, all data)" - needs 2 line(s), ~1 available
* `cpi22000000000000e04` card label 8pt (wraps): "Critical movement (count)" - needs 2 line(s), ~1 available
* `cpi22000000000000e05` card label 8pt (wraps): "Recurring critical (2 wks)" - needs 2 line(s), ~1 available
* `cpi22000000000000f01` card value [Management Focus] 11pt: "Review 12 project(s) breaching the provisional attention rule  |  Investigate 1,234 KPI(s)" - needs ~2451 px on ONE line, 1240 px available
* `cpi22000000000000g01` textbox (wraps): "Consultant Accountability Framework - Governance Pending / No individual consultant score " - 3 line(s) need ~46 px of 44 px
* `cpi22000000000000n0b` textbox (wraps): "Rates = assessments in status / rated assessments (On Target + At Risk + Critical) for the" - 3 line(s) need ~41 px of 30 px
* `cpi22000000000000n0f` textbox (wraps): "First four cards: consultant Data_Export (connected) - denominator = exported KPI rows. La" - 2 line(s) need ~27 px of 30 px
* `cpi22000000000000r05` card value [Submission Coverage Display] 11pt: "No register rows for week" - needs ~201 px on ONE line, 120 px available
* `cpi22000000000000r06` card value [Input Completion Display] 11pt: "Required inputs not stated" - needs ~209 px on ONE line, 120 px available
* `cpi22000000000000r07` card value [Evidence Completeness Display] 11pt: "Evidence requirement not stated" - needs ~250 px on ONE line, 120 px available
* `cpi22000000000000r08` card value [Locally Ready Display] 11pt: "No register rows for week" - needs ~201 px on ONE line, 120 px available
* `cpi22000000000000r09` card value [Late Submissions Display] 10pt: "Not Defined - Submission Cut-off Pending" - needs ~293 px on ONE line, 120 px available

## Project & Contractor Performance (`c162e60030ed50058770`)

**Final geometry:** canvas 1280x1510 FitToWidth, 35 visuals, section labels at y = 126, 308, 416, 696, 946, 1276.

**Previous design defects**

* Area/project slicers at y=4 while the week slicer sat at y=8 (header misalignment)
* Profile row of 6 unequal cards (110-300 px): contractor/department names predicted to truncate
* Trend card 'No comparable prior week' at 13 pt predicted to truncate
* Navigator truncation

**Corrective changes**

* Header slicers aligned to y=8 / h=56 (positions only; bindings and filters untouched)
* Profile re-composed as 2 x 3 equal context cards (416 px) - worst-case names fit at 11 pt
* Health row = 6 equal primary cards; trend shown by colour on the like-for-like card instead of a text card
* Drill-through binding and Back button unchanged

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12.0, right=1268.1 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 6 rows consistent; documented asymmetric: ['Banner row: project-in-focus 620 + provenance 632 = approved banner geometry (note 620 / provenance 632)'] |
| Geometry | Section labels start at x=12, full content width | **PASS** | 6 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (54 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

## Risk & Exceptions (`c4f21cceb79835b9c77e`)

**Final geometry:** canvas 1280x1398 FitToWidth, 32 visuals, section labels at y = 126, 234, 494, 774, 1124.

**Previous design defects**

* Consultant/area/project slicers at y=4 vs week slicer at y=8
* Provenance card too narrow
* Navigator truncation

**Corrective changes**

* Header slicers aligned (positions only)
* Approved banner geometry; disclaimer kept inside two lines at 9 pt
* Concentration bars equal width/gap; attention queue unchanged in logic

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12.0, right=1268.0 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 4 rows consistent |
| Geometry | Section labels start at x=12, full content width | **PASS** | 5 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (45 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

## Model Assurance (`b3e7f1a2c4d5e6f708192a`)

**Final geometry:** canvas 1280x1398 FitToWidth, 52 visuals, section labels at y = 126, 386, 494, 766, 956, 1064.

**Previous design defects**

* Grid widths 206/248 px chosen ad hoc; navigator; sections started at y=116 under a nav strip

**Corrective changes**

* Approved banner geometry (assurance disclaimer + provenance); integrity grid 6 x 3 and QA-gate grid 5 x 2 on the 4 px card gap
* All existing check cards and their bindings kept; still hidden in reading view

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12.0, right=1268.0 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 9 rows consistent |
| Geometry | Section labels start at x=12, full content width | **PASS** | 6 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (91 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

## KPI Governance & Readiness (`e2e87abe0a37b616f881`)

**Final geometry:** canvas 1280x1258 FitToWidth, 25 visuals, section labels at y = 126, 234, 564, 894.

**Previous design defects**

* Banner note (mandatory-framework warning) needed more lines than its box
* Navigator truncation

**Corrective changes**

* Approved banner geometry with a shortened (meaning-preserving) warning; full 11 / 23 / readiness detail kept in the docs
* Sections from y=126, 8 px rhythm; governance cards = one equal primary row

| Area | Check | Result | Detail |
|---|---|---|---|
| Geometry | Off-canvas elements | **PASS** | none |
| Geometry | Outer margins 12 px / right edge 1268 | **PASS** | left=12, right=1268.0 |
| Geometry | All body visuals inside the content area | **PASS** | none |
| Geometry | Unintended overlaps (header-band overlays excluded) | **PASS** | none |
| Geometry | Slicers unobstructed | **PASS** | none |
| Geometry | Header slicers aligned (y 8, height 56) | **PASS** | [[8, 56]] |
| Geometry | Card rows: equal heights, equal widths (unless documented), equal gaps | **PASS** | 4 rows consistent |
| Geometry | Section labels start at x=12, full content width | **PASS** | 4 labels |
| Geometry | Vertical rhythm (4-12 px between blocks; content starts under each label) | **PASS** | consistent |
| Typography | Static text fit (37 text elements, worst-case dynamic values) | **REQUIRES DESKTOP VALIDATION** | 0 predicted truncation(s); remainder predicted to fit |
| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |
| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |
| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |
| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |

