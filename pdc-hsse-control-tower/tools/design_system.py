"""Derive the PDC HSSE design system from the APPROVED Consultant page and write DESIGN_SYSTEM.json.
Tokens are measured from the page's real geometry/formatting (evidence recorded next to each token);
the builder for the other pages imports TOKENS from this module."""
import json, glob, os, collections, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPI = os.path.join(ROOT, "PDC_KPI_Dashboard.Report", "definition", "pages", "a91c7e26b53d405fb183")

TOKENS = {
    "canvas": {"width": 1280, "displayOption": "FitToWidth", "height_rule": "content bottom + 12, any length (vertical scroll)"},
    "grid": {"margin_x": 12, "content_left": 12, "content_right": 1268, "content_width": 1256, "base_unit": 4,
             "card_gap": 4, "panel_gap": 8, "section_gap": 8, "label_to_content": 0},
    "header": {"x": 0, "y": 0, "width": 1280, "height": 72, "background": "ThemeDataColor 2 @ 0.6",
               "title_pt": 20, "subtitle_pt": 10, "title_color": "#0B3A5B", "subtitle_color": "#667085",
               "slicer_y": 8, "slicer_height": 56, "slicer_gap": 4, "slicer_right_edge": 1274},
    "banner_row": {"y": 76, "height": 46, "note": {"x": 12, "width": 620}, "provenance_card": {"x": 636, "width": 632, "value_pt": 10, "label_pt": 8}},
    "first_section_y": 126,
    "section_label": {"height": 22, "code_pt": 10, "title_pt": 10, "question_pt": 9, "code_color": "#667085", "title_color": "#0B3A5B"},
    "card_families": {
        "primary":   {"height": 78, "value_pt": 20, "label_pt": 9, "use": "headline performance KPIs (achievement, rates, attention)"},
        "context":   {"height": 74, "value_pt_numeric": 20, "value_pt_text": 11, "label_pt": 9, "use": "identity, scope, reporting period"},
        "assurance": {"height": 78, "value_pt_numeric": 20, "value_pt_text": 11, "label_pt": 9, "use": "coverage, completeness, governance readiness"},
        "exception": {"height": 58, "value_pt": 16, "label_pt": 8, "use": "recurrence / movement counts in compact grids"},
        "context_line": {"height": 36, "value_pt": 9, "label_pt": 7, "use": "comparison line under a primary card (V2.4 pages)"}},
    "panels": {"border_px": 1, "border_color": "ThemeDataColor 2 @ 0.6", "radius_px": 12, "background": "#FFFFFF",
               "title_pt": 11, "title_color": "#0B3A5B", "title_wrap": "theme default (titleWrap: true)"},
    "cards": {"outline_px": 1, "outline_color": "ThemeDataColor 2 @ 0.6", "radius": 12, "fill": "transparent", "padding_px": 4},
    "tables": {"header_pt": 9, "body_pt": 9, "dense_body_pt": 8, "header_color": "#0B3A5B", "word_wrap": True, "totals": False},
    "typography": {"font_family": "theme default (Segoe UI)", "min_readable_pt": 8, "notes_pt": 8,
                   "data_state_text_pt": "11 in cards / table body size in tables"},
    "colors": {"navy": "#0B3A5B", "ink": "#344054", "muted": "#667085", "provenance": "#B54708",
               "on_target": "#12B76A", "at_risk": "#F79009", "critical": "#D92D20", "missing_or_pending": "#98A2B3",
               "no_assessment": "#D0D5DD", "panel": "#FFFFFF",
               "rule": "Green/amber/red only for performance status; grey for missing, not rated or governance pending - never red for missing data."},
    "number_formats": {"rate": "0.0%", "change_pp": "+0.0;-0.0;0.0 (pp in label)", "count": "#,0", "movement": "+#,0;-#,0;0"},
    "text_fit": {"glyph_width_factor": 0.55, "pt_to_px": 1.333, "card_value_wraps": False, "card_label_wraps": True,
                 "rule": "A card value is single-line: worst-case text length x pt x 1.333 x 0.55 must fit width - 16 px. Long dynamic text goes to a wrapping table or textbox."},
    "tooltips": {"policy": "Default Power BI tooltips only; no essential conclusion depends on hover."},
    "navigation": {"policy": "Report page tabs + drill-through + Back. No page-navigator visual (V2.4: its fixed-width buttons truncate long page names)."},
}

def evidence():
    vs = [json.load(open(f)) for f in glob.glob(os.path.join(CPI, "visuals", "*", "visual.json"))]
    ev = collections.defaultdict(collections.Counter)
    xs = [v["position"]["x"] for v in vs if v["position"]["y"] >= 72]
    rights = [v["position"]["x"] + v["position"]["width"] for v in vs if v["position"]["y"] >= 72]
    ev["content_left_px"][min(xs)] += 1; ev["content_right_px"][round(max(rights), 1)] += 1
    rows = collections.defaultdict(list)
    for v in vs:
        if v["visual"]["visualType"] == "cardVisual": rows[v["position"]["y"]].append(v)
    for y, r in rows.items():
        r.sort(key=lambda v: v["position"]["x"])
        for a, b in zip(r, r[1:]):
            ev["card_gap_px"][round(b["position"]["x"] - a["position"]["x"] - a["position"]["width"], 1)] += 1
        for v in r:
            ev["card_height_px"][v["position"]["height"]] += 1
            ev["card_value_pt"][v["visual"]["objects"]["value"][0]["properties"]["fontSize"]["expr"]["Literal"]["Value"]] += 1
            ev["card_label_pt"][v["visual"]["objects"]["label"][0]["properties"]["fontSize"]["expr"]["Literal"]["Value"]] += 1
    for v in vs:
        if v["visual"]["visualType"] == "textbox" and v["position"]["height"] == 22: ev["section_label_x"][v["position"]["x"]] += 1
        b = v["visual"].get("visualContainerObjects", {}).get("border")
        if b: ev["panel_radius"][b[0]["properties"]["radius"]["expr"]["Literal"]["Value"]] += 1
    pj = json.load(open(os.path.join(CPI, "page.json")))
    return {"page": f"{pj['displayName']} ({pj['width']}x{pj['height']}, {pj['displayOption']})",
            **{k: dict(sorted(c.items(), key=lambda kv: -kv[1])) for k, c in ev.items()}}

if __name__ == "__main__":
    out = {"name": "PDC HSSE Control Tower design system", "version": "V2.4",
           "source_of_truth": "Approved Consultant Performance Intelligence page (v2.2, commit e034f3d) - measured, not imposed",
           "applies_to": "every executive-facing page except the frozen Consultant page (which defines it)",
           "tokens": TOKENS, "measured_evidence_from_approved_page": evidence()}
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "DESIGN_SYSTEM.json"), "w"), indent=2)
    print(json.dumps(out["measured_evidence_from_approved_page"], indent=1))
