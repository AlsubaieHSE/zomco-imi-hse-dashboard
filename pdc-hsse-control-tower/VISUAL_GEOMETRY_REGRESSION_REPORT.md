# VISUAL_GEOMETRY_REGRESSION_REPORT

**Result: PASS** - before-state recorded in `BEFORE_fingerprint.json` before any V2.4.1 change; after-state computed from the release candidate by `tools/qa/release_fingerprint.py`.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Visual geometry identical on ALL pages (x, y, width, height, z, tab order, type; page canvas) | **PASS** | 7 pages, 269 visuals compared; differences: none |
| 2 | Report files: only the documented, authorised files changed | **PASS** | 281 files compared; changed: ['PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json']; unauthorised: none |
| 3 | All existing measures unchanged (expression, format, folder) | **PASS** | 177 measures compared; changed: none; added: none |
| 4 | Relationships unchanged | **PASS** | 16 compared; removed none; added none |
| 5 | No existing column removed or retyped | **PASS** | removed: none; retyped: none |

## Per-page geometry (before = after)

| Page | Canvas | Visuals | Geometry differences |
|---|---|---|---|
| Executive Overview (`845358614650a1624700`) | 1280 x 1558 FitToWidth | 44 | 0 |
| Operation Area Performance (`1d14f92274e72e0e1204`) | 1280 x 1450 FitToWidth | 21 | 0 |
| Consultant Performance Intelligence (`a91c7e26b53d405fb183`) | 1280 x 1720 FitToWidth | 60 | 0 |
| Project & Contractor Performance (`c162e60030ed50058770`) | 1280 x 1510 FitToWidth | 35 | 0 |
| Risk & Exceptions (`c4f21cceb79835b9c77e`) | 1280 x 1398 FitToWidth | 32 | 0 |
| Model Assurance (`b3e7f1a2c4d5e6f708192a`) | 1280 x 1398 FitToWidth | 52 | 0 |
| KPI Governance & Readiness (`e2e87abe0a37b616f881`) | 1280 x 1258 FitToWidth | 25 | 0 |

## Authorised report-file changes (the ONLY visual JSON change)

* `PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json`

## Model objects added (additive, entity normalization)

* DimConsultant[Consultant_Display_Name]
* DimConsultant[Consultant_Short_Name]
* DimConsultant[Consultant_Name_Source]
* DimConsultant[Entity_Source_Type]
* DimProject[Department_Code]
* DimProject[Department_Short_Name]
* DimProject[Operation_Area_Name]
* DimProject[Contractor_ID]
* DimProject[Contractor_Full_Name]
* DimProject[Contractor_Short_Name]
* DimProject[Contractor_Entity_Source_Type]
* DimProject[Contractor_Binding_Method]
* DimProject[Project_Short_Name]
* DimProject[Site_Location]
* DimProject[Project_Type]
* DimProject[Voltage_Level]
* DimProject[Project_Status]
* DimProject[Project_Entity_Source_Type]
* DimProject[Project_Binding_Method]
* DimProject[Project_Name_Source]
* DimProject[Contractor_Name_Source]
* FactKPI[Department_Code]
* FactKPI[Contractor_ID]
* FactKPI[Consultant_Name_Source]
* FactKPI[Project_Name_Source]
* FactKPI[Contractor_Name_Source]

### Why that one file changed

`Project & Contractor Performance` → project slicer `f1b2c3d4e5f6a7b80003` carried a **saved selection** on the placeholder value `'EOA Demo Project 02-05'` (`visual.objects.general[0].properties.filter`, present since the v2.1 baseline). After normalization that value no longer exists, so the saved selection would filter the whole page to blank. The `general` object (47 lines: the filter only) was removed; nothing else in the file changed (byte-exact rewrite verified before writing). The slicer now opens on all projects, which matches the page's own default text ("All projects in scope (n) - select or drill through to one"). Field binding, position, size, formatting and header: unchanged.

Earlier inventories missed this saved selection because they truncated the filter JSON (V2.2 slicer inventory, 300 characters). It is disclosed here.

## Entity-name display impact (data changes, geometry unchanged)

27 field bindings in 22 visuals display an entity name. Their geometry is identical; the **text they show is longer**. Characters: before = prototype placeholder, after = longest / median governed name in the entity master.

| Page | Visual | Type | Size (px) | Field | Before | After max / median | Expected behaviour | Status |
|---|---|---|---|---|---|---|---|---|
| Executive Overview | `e0a2b3c4d5e6f7a80003` | tableEx | 880x296 | `DimProject[Project_Name]` | 22 | 60 / 43 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Executive Overview | `e0a2b3c4d5e6f7a80003` | tableEx | 880x296 | `DimProject[Contractor_Name]` | 17 | 40 / 34 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Operation Area Performance | `a0c1e2000000000000p1` | tableEx | 413x250 | `DimProject[Project_Name]` | 22 | 60 / 43 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Operation Area Performance | `x23oadp0000000000001` | tableEx | 413x250 | `DimProject[Department]` | 8 | 32 / 19 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Operation Area Performance | `x23oamx0000000000001` | pivotTable | 1256x300 | `DimProject[Department]` | 8 | 32 / 19 | matrix row header: the column widens or the text wraps | REQUIRES DESKTOP VALIDATION |
| Operation Area Performance | `x23oamx0000000000001` | pivotTable | 1256x300 | `DimProject[Project_Name]` | 22 | 60 / 43 | matrix row header: the column widens or the text wraps | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `c1b2c3d4e5f6a7b80003` | slicer | 190x56 | `DimConsultant[Consultant_Name]` | 18 | 28 / 23 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `c1b2c3d4e5f6a7b80040` | tableEx | 1256x290 | `DimProject[Project_Name]` | 22 | 60 / 43 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `c1b2c3d4e5f6a7b80040` | tableEx | 1256x290 | `DimProject[Department]` | 8 | 32 / 19 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `c1b2c3d4e5f6a7b80040` | tableEx | 1256x290 | `DimProject[Contractor_Name]` | 17 | 40 / 34 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `cpi22000000000000a01` | cardVisual | 200x74 | `[Consultant Display Name]` | 18 | 28 / 23 | card value: single line, assessed by the text-fit audit | FAIL (needs ~285 px on ONE line, 184 px available) |
| Consultant Performance Intelligence (frozen) | `cpi22000000000000c01` | tableEx | 1256x300 | `DimConsultant[Consultant_Name]` | 18 | 28 / 23 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `cpi22000000000000s05` | slicer | 140x56 | `DimProject[Department]` | 8 | 32 / 19 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Consultant Performance Intelligence (frozen) | `cpi22000000000000s06` | slicer | 150x56 | `DimProject[Contractor_Name]` | 17 | 40 / 34 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Project & Contractor Performance | `f1b2c3d4e5f6a7b80003` | slicer | 246x56 | `DimProject[Project_Name]` | 22 | 60 / 43 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Project & Contractor Performance | `x23prfc0000000000001` | cardVisual | 620x46 | `[Project Display]` | 22 | 60 / 43 | card value: single line, assessed by the text-fit audit | REQUIRES DESKTOP VALIDATION (needs ~483 px on ONE line, 604 px available) |
| Project & Contractor Performance | `x23prp10000000000003` | cardVisual | 416x74 | `[Project Department Display]` | 8 | 32 / 19 | card value: single line, assessed by the text-fit audit | REQUIRES DESKTOP VALIDATION (needs ~379 px on ONE line, 400 px available) |
| Project & Contractor Performance | `x23prp20000000000001` | cardVisual | 416x74 | `[Project Contractor Display]` | 17 | 40 / 34 | card value: single line, assessed by the text-fit audit | REQUIRES DESKTOP VALIDATION (needs ~346 px on ONE line, 400 px available) |
| Project & Contractor Performance | `x23prp20000000000002` | cardVisual | 416x74 | `[Project Consultant Display]` | 18 | 28 / 23 | card value: single line, assessed by the text-fit audit | REQUIRES DESKTOP VALIDATION (needs ~241 px on ONE line, 400 px available) |
| Risk & Exceptions | `c4f21cce0000000000b2` | clusteredBarChart | 308x250 | `DimProject[Project_Name]` | 22 | 60 / 43 | category axis: Power BI shortens long labels with an ellipsis; the tooltip shows the full name | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `c4f21cce0000000000d1` | tableEx | 748x240 | `FactKPI[Project_Name]` | 22 | 60 / 43 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `c4f21cce0000000000p1` | tableEx | 1256x320 | `DimProject[Project_Name]` | 22 | 60 / 43 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `c4f21cce0000000000p1` | tableEx | 1256x320 | `DimProject[Contractor_Name]` | 17 | 40 / 34 | table cell: the column widens or the text wraps; a horizontal scroll bar can appear | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `c4f21cce0000000000s1` | slicer | 182x56 | `FactKPI[Consultant_Name]` | 18 | 28 / 23 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `c4f21cce0000000000s3` | slicer | 246x56 | `DimProject[Project_Name]` | 22 | 60 / 43 | dropdown: a long name is cut with an ellipsis in the box and the list | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `x23rkcn0000000000001` | clusteredBarChart | 308x250 | `DimProject[Contractor_Name]` | 17 | 40 / 34 | category axis: Power BI shortens long labels with an ellipsis; the tooltip shows the full name | REQUIRES DESKTOP VALIDATION |
| Risk & Exceptions | `x23rkcn0000000000002` | clusteredBarChart | 308x250 | `DimProject[Department]` | 8 | 32 / 19 | category axis: Power BI shortens long labels with an ellipsis; the tooltip shows the full name | REQUIRES DESKTOP VALIDATION |

### Owner decision needed — frozen Consultant page profile card

The `Consultant Performance Intelligence` profile card `cpi22000000000000a01` ([Consultant Display Name], value 13 pt, 184 px usable) is predicted to **cut the governed consultant names**: they are 20–28 characters and need about 191–267 px on one line (median 219 px). The placeholder `Demo Consultant 01` (18 characters, about 172 px) fitted. The card's default text `All consultants - select one` already exceeded the width in V2.4 (recorded then; your decision: *Verify first, no change*).

Nothing was changed: the page is frozen and this release may not resize or rebind visuals. Options for a separate, approved change: (a) bind the card to `Consultant_Short_Name` (14–22 characters, about 133–210 px — fits for most, not all); (b) widen the profile row; (c) accept the ellipsis (the full name stays visible in the consultant slicer and the comparison table). Desktop check DT-11 confirms the rendered result. The estimate uses an average Segoe UI glyph width, so it is a prediction, not a measurement.

No visual was resized and no binding was switched to a short-name field: the brief allows a binding change only where it *must* change, and every visual already binds the normalized field (the values were normalized in place). Short names (`Project_Short_Name`, `Contractor_Short_Name`, `Department_Short_Name`, `Consultant_Short_Name`) now exist in the model if the owner later wants the three 308 px bar charts or the narrow slicers rebound - that would be a separate, approved change.

Text fit is predicted statically (`VISUAL_GEOMETRY_AUDIT.json`, re-run with the longest governed names); rendered truncation can only be confirmed in Power BI Desktop.
