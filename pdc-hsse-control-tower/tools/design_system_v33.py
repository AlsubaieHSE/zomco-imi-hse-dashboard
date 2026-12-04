"""PDC HSSE Executive Control Tower - governed design system V3.3.

Extends the V2.4 tokens (tools/design_system.py, measured from the approved Consultant page) with the V3.3 engineering rules:
filter bar, explicit card insets, real-metric text fit, content-sized card families and the documented layering.
Every formatting property named here is either already used by the V3.2 report or catalogued in the Power BI base theme
(checked by tools/qa/format_props_check.py). Writes DESIGN_SYSTEM_V3.3.json when run.
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design_system import TOKENS as V24  # noqa: E402

T = copy.deepcopy(V24)
T["canvas"] = {"width": 1280, "displayOption": "FitToWidth",
               "height_rule": "content bottom + 12 px; pages scroll vertically. Fixed canvas - NOT a responsive layout.",
               "v33_heights": {"Executive Overview": 1600, "Operation Area Performance": 1678,
                               "Consultant Performance Intelligence": 2152, "Project & Contractor Performance": 1582,
                               "Risk & Exceptions": 1978, "Model Assurance": 1426, "KPI Governance & Readiness": 1262}}
T["header"].update({"short_code_slicers": {"operation_area": {"x": 946, "width": 160}, "reporting_week": {"x": 1110, "width": 164},
                                           "kpi_domain": {"x": 846, "width": 260}},
                    "release_stamp": "subtitle ends with '|  Release V3.3' on every page"})
T["filter_bar"] = {"y": 76, "height": 56, "gap_below": 4, "pages": ["Consultant Performance Intelligence",
                                                                     "Project & Contractor Performance", "Risk & Exceptions"],
                   "rule": "Slicers on named entities (consultant, project, department, contractor) live in the filter bar, sized to the "
                           "longest governed value; slicers on short codes (area, week, KPI domain) stay in the header.",
                   "grid": {"three_slicers": "3 x 416 px", "two_slicers": "620 + 632 px", "one_slicer": "620 px + identity card 632 px"}}
T["banner_row"]["y_with_filter_bar"] = 136
T["cards"].update({"container_padding_px": 4, "inner_padding_px": 6,
                   "inner_padding_property": "objects.padding.paddingUniform (cardVisual, theme-catalogued)",
                   "text_area": "width - 2 x 4 - 2 x 6 = width - 20 px"})
T["card_families"]["identity"] = {"height": 74, "value_pt": 16, "label_pt": 9,
                                  "use": "consultant identity: full name of every governed consultant on one line (620 px)"}
T["card_families"]["register_status"] = {"height": 78, "value_pt": 10, "label_pt": 9,
                                         "use": "submission-register status texts (Source Not Connected ... Not Defined - Submission Cut-off Pending)"}
T["content_sized_rows"] = {
    "rule": "Cards in one row share height. Widths are equal within a row unless the row is listed here: a content-sized row gives "
            "each card the width its longest legitimate state needs (measured by tools/qa/textfit_v33.py).",
    "rows": {"cpi_A1_identity": ["cpi22000000000000a01", "cpi22000000000000a02", "cpi22000000000000a03", "cpi22000000000000a08"],
             "cpi_A2_coverage": ["cpi22000000000000a04", "cpi22000000000000a05", "cpi22000000000000a06", "cpi22000000000000a07",
                                 "cpi22000000000000a09"],
             "cpi_F2_register": ["cpi22000000000000r05", "cpi22000000000000r06", "cpi22000000000000r07", "cpi22000000000000r08",
                                 "cpi22000000000000r09"],
             "project_A2_people": ["x23prp20000000000001", "x23prp20000000000002", "x23prp20000000000003"]}}
T["layering"] = {"rule": "Overlap is allowed only where documented here.",
                 "intentional": ["Header band (y < 72): slicers and the Back button sit on the full-bleed header textbox (z above it)."]}
T["section_label"].update({"height": "22 px (grows by reflow if a label wraps)", "container_padding": "4/4/2/2 px (l/r/t/b)"})
T["text_fit"] = {"engine": "tools/qa/textfit_v33.py", "font_proxy": "Liberation Sans (Arial metrics) x 1.03 safety",
                 "worst_case": "every DAX state of each text measure x longest governed entity values x largest dataset numbers",
                 "card_value": "single line, must fit width - 20 px", "card_label": "wraps; lines x 1.3 x pt must fit the height left",
                 "slicer": "header 12 pt semibold one line; dropdown value 10 pt incl. 'Multiple selections'",
                 "bar_axis": "category labels <= 30% of chart width (model)", "tables": "word wrap on; single-measure cells sized by line count",
                 "status": "PREDICTED only - Power BI Desktop rendering not measured"}
T["slicers"] = {"style": "Dropdown, header bold with explicit text, single-select as in V3.2", "default_week": "Week 39 via measure-based "
                "saved filter (unchanged)", "saved_entity_literals": "none (V2.4.1 removed them; V3.3 adds none)",
                "sync": "no sync groups (unchanged)"}
T["tables"].update({"management_focus": "single-cell tableEx, values 10 pt word wrap (cpi22000000000000f01)"})
T["charts"] = {"bar_charts_with_entity_axes": "width >= label / 0.30; full names, no abbreviation",
               "titles": "11 pt bold navy, titleWrap (theme), <= 2 lines", "colors": "status colours only for status"}
T["navigation"]["v33"] = "Unchanged: page tabs, drill-through on Contract No. to the Project page, Back button; no new navigators."
T["tooltips"]["v33"] = "Unchanged: default tooltips. Full names are shown on the canvas, so no identity depends on hover."
T["provenance_banner"] = {"measure": "Data Provenance Status", "text": "DEMO / SYNTHETIC SOURCE (Demo_Flag = DEMO) - illustrative, "
                          "not verified performance", "colour": T["colors"]["provenance"], "placement": "banner row on every page"}

if __name__ == "__main__":
    out = {"name": "PDC HSSE Executive Control Tower design system", "version": "V3.3", "extends": "V2.4 tokens (tools/design_system.py)",
           "native_schema_only": True, "tokens": T}
    json.dump(out, open(sys.argv[1], "w"), indent=2, ensure_ascii=False)
    print("written", sys.argv[1])
