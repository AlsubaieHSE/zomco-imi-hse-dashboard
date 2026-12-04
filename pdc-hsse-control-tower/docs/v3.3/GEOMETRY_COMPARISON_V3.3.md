# Geometry comparison V3.2 -> V3.3

Static comparison of `position` in every visual.json (V3.2 = git e5d353e). Width stays 1280 on every page; heights grow because rows were split or given the height their text needs. Fixed canvas, vertical scroll - not responsive.

| Page | V3.2 canvas | V3.3 canvas | Height +px | Visuals | Moved | Resized |
|---|---|---|---|---|---|---|
| Executive Overview | 1280 x 1558 | 1280 x 1600 | 42 | 44 | 39 | 17 |
| Operation Area Performance | 1280 x 1450 | 1280 x 1678 | 228 | 21 | 16 | 5 |
| Consultant Performance Intelligence | 1280 x 1720 | 1280 x 2152 | 432 | 60 | 59 | 49 |
| Project & Contractor Performance | 1280 x 1510 | 1280 x 1582 | 72 | 35 | 33 | 21 |
| Risk & Exceptions | 1280 x 1398 | 1280 x 1978 | 580 | 32 | 31 | 18 |
| Model Assurance | 1280 x 1398 | 1280 x 1426 | 28 | 52 | 48 | 19 |
| KPI Governance & Readiness | 1280 x 1258 | 1280 x 1262 | 4 | 25 | 21 | 5 |

* Visual IDs: 269 before, 269 after, identical set: **True** (nothing created or deleted).
* z-order and tab order unchanged for every visual: **True** (reading order follows the unchanged V3.2 sequence; rows were re-flowed top-to-bottom without reordering sections).
* Per-visual before/after coordinates: `VISUAL_INVENTORY_BEFORE_AFTER.csv`; operation log with the reason for each move: `LAYOUT_OPERATIONS_LOG.json`.
