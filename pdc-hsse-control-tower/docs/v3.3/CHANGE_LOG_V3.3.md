# Change log V3.3 - Executive Visual Engineering

Base: V3.2 (git e5d353e). Scope: report presentation only.

## Unchanged (proven)
* Data: V3.2 data root and 20 workbooks byte-identical (52 + 20 files hashed; 474,903 records, 12,177 W39) - `PROTECTED_DATA_REGRESSION_V3.3.md`.
* Semantic model: every file byte-identical; 177 measures, 16 relationships, Power Query unchanged - `SEMANTIC_MODEL_REGRESSION_V3.3.md`.
* Pages: 7, same order and visibility; page filters, drill-through binding, interactions, saved filters (Week 39 default), bookmarks (none).
* Visuals: 269, same IDs; none created or deleted; z-order and tab order unchanged.

## Changed
| Area | Change |
|---|---|
| All pages | card inner padding 6 px + container 4 px (deterministic insets); section labels / notes padding 2 px top-bottom; text-fit height reflow; "Release V3.3" in every header (added on the Consultant page, which had no stamp) |
| Header slicers | standard positions: Area x 946 / 160 px, Week x 1110 / 164 px, KPI domain x 846 / 260 px |
| Filter bar (new row, y 76) | Consultant page: Consultant, Department, Contractor (3 x 416). Project page: Project (620) + project-in-focus card. Risk page: Consultant (620) + Project (632) |
| Consultant page | A split into identity row (a01 620 px, 16 pt) and coverage row; B split 5 + 4; F split 4 + 5 (register cards 10 pt, content-sized); E and notes given needed height; height 1720 -> 2152 |
| Consultant page `cpi22000000000000f01` | Management Focus: card -> single-cell wrapped table, same measure (only functional-binding change in the release: role Data -> Values) |
| Project page | KPI-domain chart 668 px; recurrence cards 3 x 192; people row 380 / 492 / 376; provenance spans the banner row |
| Risk page | exception concentration: projects full width, contractors full width, departments 716 + area 536 |
| Area page | departments and projects tables side by side; KPI-domain chart on its own full-width row |
| KPI Governance | scatter 580 px, KPI-domain chart 672 px; KPI-domain slicer 260 px |
| Repository hygiene | real company names used only as length-test strings in V2.4 QA tools/records replaced with neutral examples |

## New tools
`tools/build_v33_layout.py`, `tools/design_system_v33.py`, `tools/build_v33_docs.py`, `tools/build_v33_package.py`,
`tools/qa/textfit_v33.py`, `tools/qa/v33_inventory.py`, `tools/qa/v33_visual_qa.py`. New record `CONSULTANT_V3.3_ENGINEERED_BASELINE.json`
(the v2.2 `CONSULTANT_APPROVED_BASELINE.json` is kept as history).

## Limitations
* Text fit is predicted from font metrics, not measured in Power BI Desktop. Bar-axis label limit is a 30% model.
* Desktop rendering, refresh, PDF export and screenshots: NOT TESTED.
* Final visual acceptance remains with the owner after Desktop review.
