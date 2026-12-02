# DESIGN_SYSTEM_GUIDELINES: PDC HSSE Control Tower (V2.4)

**Source of truth.** The approved **Consultant Performance Intelligence** page (v2.2, commit `e034f3d`) is the source of truth.

Every token below was **measured** from that page; nothing was imposed on it. The measured evidence is recorded in `DESIGN_SYSTEM.json → measured_evidence_from_approved_page`:
- content runs from 12 to 1268 px;
- all 28 card gaps are 4 px;
- card heights are 78 / 74 / 58;
- labels are 9 pt (27 cards) and 8 pt (10 cards);
- section labels sit at x = 12;
- panel radius is 12.

The tokens are applied in code: `tools/design_system.py` holds them and `tools/build_pages_v24.py` builds the pages from them. A design rule therefore cannot drift silently.

## 1. Canvas and grid

| Token | Value | Why |
|---|---|---|
| Canvas | 1280 px wide, **FitToWidth**, height = content + 12 | Same as the approved page; long analytical pages scroll instead of shrinking text |
| Content area | x 12 → 1268 (1256 px) | Measured on the approved page |
| Base unit | 4 px | Every gap is a multiple of 4 |
| Card gap | 4 px | Measured: 28 of 28 gaps |
| Panel gap | 8 px | Between charts, tables and card grids |
| Section rhythm | label (22 px), content directly below, **8 px** to the next label | Keeps the reading order "question → evidence" |

## 2. Page skeleton (identical on every executive page)

| Zone | Geometry |
|---|---|
| Header band | 0, 0, 1280 × 72. Background is theme colour 2 at 60%. Title 20 pt bold navy; subtitle 10 pt muted, ending with the release stamp. |
| Header slicers | y = 8, h = 56, right edge 1274, 4 px apart. They sit over the header band by design. |
| Banner row | y = 76, h = 46. Left: note or "in focus" card at x 12, w 620. Right: provenance card at x 636, w 632. |
| First section label | y = 126 |
| Sections | Lettered A, B, C… Each starts with a 22 px label carrying the management question. |

## 3. Component families

| Family | Height | Value | Label | Used for |
|---|---|---|---|---|
| Primary | 78 | 20 pt bold navy (semantic colour only where a governed status exists) | 9 pt bold muted, wraps | Achievement, rates, attention |
| Context line | 36, under a primary card with a 4 px gap | 9 pt muted | 7 pt | "Compared with / Basis / Period" text |
| Context | 74 | 11 pt for text | 9 pt | Identity: contract, contractor, consultant, area, department, reporting status |
| Assurance | 78 | 20 pt numeric, 11 pt text | 9 pt | Coverage, completeness, governance readiness |
| Exception grid | Grid cell (2 × 3, 3 × 2, 2 × 2) | 20 pt | 9 pt | Newly / recurring / persistent / resolved counts |

**Rule:** within a row, cards have identical width, height and fonts. Unequal widths are allowed only when documented as hierarchy (registered in `tools/qa/visual_audit.py`). Two are registered:
- the approved profile row;
- the Project "in focus + provenance" banner, which reuses the approved banner widths.

## 4. Text and truncation policy

* **Card values are single-line.** Power BI cards do not wrap values, and no wrap property was observed in Desktop-authored files. A card may hold text only if its **worst-case** value fits: characters × pt × 1.333 × 0.55 ≤ width − 16 px.
* **Card labels wrap.** Their `textWrap` is confirmed in Desktop-authored visuals. They must fit the lines available.
* **Long dynamic text goes into wrapping containers:**
  - recommendations go into a table (`ExecFocusPrompt` × `[Focus Prompt]`);
  - notes go into text boxes sized for their line count.
* **Font size floor.** The minimum readable size is 8 pt. Body text is 9 pt, notes 8 pt. Text is never shrunk below the floor to make it fit; the layout is changed instead.
* **Wording.** Established KPI terms are not abbreviated. Shortened banner wording keeps the full meaning, and the full statement stays in the docs.
* **Navigation.** No page-navigator visual. Its equal-width buttons truncate "Consultant Performance Intelligence". Use the page tabs, drill-through and the Back button.

## 5. Colour

| Use | Colour |
|---|---|
| On target, improving | #12B76A |
| At risk | #F79009 |
| Critical, requires attention, deteriorating | #D92D20 (persistent #912018) |
| Missing, not rated, governance pending | #98A2B3 / #D0D5DD. **Never red.** |
| Text | navy #0B3A5B (titles, values), ink #344054 (body), muted #667085 (labels, notes) |
| Provenance warning | #B54708 |

## 6. Panels, tables, charts

* **Panels:** white, 1 px border in theme colour 2 at 60%, radius 12. The title is 11 pt bold navy and wraps (theme `titleWrap`).
* **Tables:** header 9 pt bold navy with word-wrap; body 9 pt (8 pt for dense registers); no totals. Conditional font colour comes from colour-helper measures only.
* **Charts:** native only (clustered bar, 100% stacked bar, line, scatter, matrix). Data labels are on, value axis hidden, legends only for more than one series. Series colours are semantic.

## 7. Number formats

| Kind | Format |
|---|---|
| Rates | `0.0%` |
| Percentage-point change | `+0.0;-0.0;0.0`, with "pp" in the label |
| Counts | `#,0` |
| Movement | `+#,0;-#,0;0` |

## 8. Governance of the design system

* **The Consultant page is frozen.** Any change to it fails `tools/qa/consultant_baseline.py`, and `tools/build_release.py` then **refuses to package**.
* **Editable pages must pass the visual audit** before release: geometry PASS and 0 predicted truncations.
* **Changing a token** means: change `tools/design_system.py`, rebuild, re-audit, and update this file.
