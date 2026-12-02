# PDF_EXPORT_ACCEPTANCE_CHECKLIST: V2.4

**Status:** all items **REQUIRE DESKTOP VALIDATION**. Nothing was exported here, and no PDF or screenshot has been produced or fabricated.

**How:** Power BI Desktop → set **Reporting Week = Week39** on each page → **File → Export → Export to PDF**. Repeat with one long-named consultant and one long-named project selected.

| ID | Check | Exec | Regional | Consultant | Project | Risk | KPI Gov |
|---|---|---|---|---|---|---|---|
| PDF-01 | No visual clipped at the page edge; nothing outside the page boundary | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-02 | Header shows the page title and the selected week (slicer value visible) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-03 | Provenance banner readable | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-04 | Every card label and value fully readable, no "…" | ☐ | ☐ | ☐ (22 predicted spots, see QA) | ☐ | ☐ | ☐ |
| PDF-05 | Chart titles, axes and legends readable at 100% zoom in the PDF viewer | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-06 | Tables: visible rows readable; note that only rows in view are exported (scroll state) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-07 | Margins look balanced (12 px content margin) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-08 | Conclusions visible without hover (headline, recommendations, attention, trend) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-09 | Semantic colours preserved (green / amber / red / grey) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| PDF-10 | Page proportions acceptable for on-screen reading (tall FitToWidth pages are expected to be tall) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |

## Known limitations to observe

- **Table visuals export only the rows currently visible.** For a complete list, export the data (… → Export data) or use the paginated layer (spec §8).
- **The matrix exports in its current expand state.** Expand it to the level being reported before exporting.
- **Hidden author page.** Model Assurance is hidden in reading view; "Export all pages" may skip it. Export it from Desktop edit view.

Record any failure with its ID and a photo, and send it to Claude Code.
