"""CPI v2.2 report builder (PBIR).

Rebuilds the 'Consultant Performance Intelligence' page and applies the small,
documented report fixes of release v2.2. Run from the project root against the
v2.1 baseline report folder:

    git checkout -- PDC_KPI_Dashboard.Report && python3 tools/build_cpi_page.py

Only formatting properties already used by visuals in this report (or defined by
the Microsoft PBIR schemas) are emitted.
"""
import json, os, shutil, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "PDC_KPI_Dashboard.Report", "definition", "pages")
CPI = "a91c7e26b53d405fb183"           # Consultant Performance Intelligence (existing page id kept)
PRJ = "c162e60030ed50058770"           # Project & Contractor Performance
MAP = "b3e7f1a2c4d5e6f708192a"         # Model Assurance (hidden)
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.7.0/schema.json"
WEEK = "Week39"                         # W39 release reporting week (matches Default_Reporting_Week_Key 202639)

NAVY, MUTED, INK, AMBER_DK = "#0B3A5B", "#667085", "#344054", "#B54708"

# ---------------------------------------------------------------- primitives
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def b(v): return lit("true" if v else "false")
def d(n): return lit(f"{n}D")
def s(t): return lit("'" + t.replace("'", "''") + "'")
def col(hex_): return {"solid": {"color": lit(f"'{hex_}'")}}
def theme_border(): return {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": 2, "Percent": 0.6}}}}}
def mref(name): return {"Measure": {"Expression": {"SourceRef": {"Entity": "Measure"}}, "Property": name}}
def cref(ent, prop): return {"Column": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}
def qref(f):
    k = "Measure" if "Measure" in f else "Column"
    return f"{f[k]['Expression']['SourceRef']['Entity']}.{f[k]['Property']}"
def proj(f, display=None):
    p = {"field": f, "queryRef": qref(f), "nativeQueryRef": qref(f).split(".", 1)[1]}
    if display: p["displayName"] = display
    return p
def measure_color(name): return {"solid": {"color": {"expr": mref(name)}}}

def container(name, x, y, w, h, z, visual, filters=None):
    v = {"$schema": VC, "name": name,
         "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
         "visual": visual}
    if filters: v["filterConfig"] = {"filters": filters}
    return v

def measure_filter(fid, measure, minimum=1):
    """Advanced visual-level filter: [measure] >= minimum (same pattern as the v2.1 consultant slicer)."""
    return {"name": fid, "field": mref(measure), "type": "Advanced",
            "filter": {"Version": 2, "From": [{"Name": "m", "Entity": "Measure", "Type": 0}],
                       "Where": [{"Condition": {"Comparison": {"ComparisonKind": 2,
                                  "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}},
                                  "Right": {"Literal": {"Value": f"{minimum}L"}}}}}]},
            "howCreated": "User"}

def container_chrome(title=None, white=True):
    o = {"background": [{"properties": {"show": b(white), **({"color": col("#FFFFFF"), "transparency": d(0)} if white else {})}}]}
    if white:
        o["border"] = [{"properties": {"show": b(True), "radius": d(12), "width": d(1), "color": theme_border()}}]
    if title:
        o["title"] = [{"properties": {"show": b(True), "text": s(title), "fontColor": col(NAVY), "bold": b(True), "fontSize": d(11)}}]
    return o

# ---------------------------------------------------------------- visual factories
def textbox(name, x, y, w, h, z, paragraphs, bg=False):
    """paragraphs: list of list of (text, size_pt, bold, color)."""
    paras = [{"textRuns": [{"value": t, "textStyle": {"fontWeight": "bold" if bo else "normal", "fontSize": f"{sz}pt", "color": c}}
                           for (t, sz, bo, c) in runs], "horizontalTextAlignment": "left"} for runs in paragraphs]
    vco = {"background": [{"properties": {"color": {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": 2, "Percent": 0.6}}}}}}}]} if bg \
        else {"background": [{"properties": {"show": b(False)}}]}
    return container(name, x, y, w, h, z, {"visualType": "textbox",
                     "objects": {"general": [{"properties": {"paragraphs": paras}}]},
                     "visualContainerObjects": vco, "drillFilterOtherVisuals": True})

def section(name, x, y, w, z, code, title, question):
    return textbox(name, x, y, w, 22, z, [[(f"{code}  ", 10, True, MUTED), (title.upper(), 10, True, NAVY),
                                          (f"     {question}", 9, False, MUTED)]])

def card(name, x, y, w, h, z, measure, label, value_size=20, value_color=NAVY, color_measure=None, label_size=9):
    val_props = {"fontColor": measure_color(color_measure) if color_measure else col(value_color),
                 "bold": b(True), "fontSize": d(value_size)}
    objects = {
        "value": [{"properties": val_props, "selector": {"id": "default"}}],
        "label": [{"properties": {"bold": b(True), "fontSize": d(label_size), "textWrap": b(True), "fontColor": col(MUTED)},
                   "selector": {"id": "default"}}],
        "shapeCustomRectangle": [{"properties": {"rectangleRoundedCurve": lit("12L")}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"lineColor": theme_border(), "weight": d(1)}, "selector": {"id": "default"}}],
        "fillCustom": [{"properties": {"show": b(False)}}],
        "layout": [{"properties": {"backgroundShow": b(False)}, "selector": {"id": "default"}}],
    }
    vco = {"background": [{"properties": {"show": b(False)}}],
           "padding": [{"properties": {"left": d(4), "right": d(4), "top": d(4), "bottom": d(4)}}]}
    return container(name, x, y, w, h, z, {"visualType": "cardVisual",
                     "query": {"queryState": {"Data": {"projections": [proj(mref(measure), label)]}}},
                     "objects": objects, "visualContainerObjects": vco, "drillFilterOtherVisuals": True})

def table(name, x, y, w, h, z, title, columns, sort=None, filters=None, colors=None, font=9):
    """columns: list of (field, display); colors: {display_queryRef: color_measure}."""
    values = [{"properties": {"fontSize": d(font), "wordWrap": b(True)}}]
    for qr, cm in (colors or {}).items():
        values.append({"properties": {"fontColor": measure_color(cm)},
                       "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": qr}})
    objects = {"columnHeaders": [{"properties": {"fontColor": col(NAVY), "bold": b(True), "wordWrap": b(True),
                                                 "autoSizeColumnWidth": b(True), "fontSize": d(font)}}],
               "values": values,
               "total": [{"properties": {"totals": b(False)}}]}
    q = {"queryState": {"Values": {"projections": [proj(f, dn) for f, dn in columns]}}}
    if sort:
        f, direction = sort
        q["sortDefinition"] = {"sort": [{"field": f, "direction": direction}], "isDefaultSort": False}
    return container(name, x, y, w, h, z, {"visualType": "tableEx", "query": q, "objects": objects,
                     "visualContainerObjects": container_chrome(title), "drillFilterOtherVisuals": True}, filters)

def slicer(name, x, y, w, h, z, field, header, single, preselect=None, filters=None):
    objects = {"data": [{"properties": {"mode": s("Dropdown")}}],
               "header": [{"properties": {"text": s(header), "bold": b(True)}}],
               "selection": [{"properties": {"strictSingleSelect": b(single), "selectAllCheckboxEnabled": b(not single)}}]}
    if preselect:
        ent, prop = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
        objects["general"] = [{"properties": {"filter": {"filter": {"Version": 2,
            "From": [{"Name": "d", "Entity": ent, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                                            "Values": [[{"Literal": {"Value": f"'{preselect}'"}}]]}}}]}}}}]
    return container(name, x, y, w, h, z, {"visualType": "slicer",
                     "query": {"queryState": {"Values": {"projections": [proj(field)]}}},
                     "objects": objects, "visualContainerObjects": {"background": [{"properties": {"show": b(False)}}]},
                     "drillFilterOtherVisuals": True}, filters)

def line_chart(name, x, y, w, h, z, title, series):
    """series: list of (measure, display, hex)."""
    data_points = [{"properties": {"fill": col(hx)}, "selector": {"metadata": f"Measure.{m}"}} for m, _, hx in series]
    objects = {"labels": [{"properties": {"show": b(False)}}],
               "dataPoint": data_points,
               "lineStyles": [{"properties": {"strokeWidth": d(3), "showMarker": b(True)}}],
               "valueAxis": [{"properties": {"gridlineShow": b(True), "gridlineStyle": s("dotted"), "showAxisTitle": b(False)}}],
               "categoryAxis": [{"properties": {"axisType": s("Scalar"), "showAxisTitle": b(True), "titleText": s("Week No."),
                                                "fontSize": d(8), "gridlineShow": b(False)}}],
               "zoom": [{"properties": {"show": b(False)}}],
               "legend": [{"properties": {"show": b(True)}}]}
    wk = cref("ReportingWeek", "Week_No")
    q = {"queryState": {"Category": {"projections": [dict(proj(wk), active=True)]},
                        "Y": {"projections": [proj(mref(m), dn) for m, dn, _ in series]}},
         "sortDefinition": {"sort": [{"field": wk, "direction": "Ascending"}], "isDefaultSort": True}}
    return container(name, x, y, w, h, z, {"visualType": "lineChart", "query": q, "objects": objects,
                     "visualContainerObjects": container_chrome(title), "drillFilterOtherVisuals": True})

def back_button(name, x, y, w, h, z):
    return container(name, x, y, w, h, z, {"visualType": "actionButton",
        "objects": {"icon": [{"properties": {"shapeType": s("back")}, "selector": {"id": "default"}}]},
        "visualContainerObjects": {"visualLink": [{"properties": {"show": b(True), "type": s("Back")}}],
                                   "title": [{"properties": {"show": b(False)}}]},
        "drillFilterOtherVisuals": True})

# ---------------------------------------------------------------- IO helpers
def write_visual(page, v):
    p = os.path.join(PAGES, page, "visuals", v["name"])
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, "visual.json"), "w", encoding="utf-8") as f:
        json.dump(v, f, indent=2, ensure_ascii=False); f.write("\n")

def load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)
def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False); f.write("\n")

# ================================================================ 1. CPI page
def build_cpi():
    vdir = os.path.join(PAGES, CPI, "visuals")
    # Carry the v2.1 action-table filter (Deficiency not null / not empty) forward verbatim.
    ORIGINAL_ACTION_FILTERS = load(os.path.join(vdir, "c1b2c3d4e5f6a7b80050", "visual.json"))["filterConfig"]["filters"]
    shutil.rmtree(vdir)                     # all visuals are re-emitted below; ids of kept visuals are reused
    V = []
    X0, W = 12, 1256
    def row(y, h, specs, z0, gap=4):
        """specs: list of (name, measure, label, width|None, kwargs). width None => equal split."""
        fixed = sum(sp[3] for sp in specs if sp[3])
        n_auto = sum(1 for sp in specs if not sp[3])
        auto = (W - gap * (len(specs) - 1) - fixed) / n_auto if n_auto else 0
        x = X0
        for i, (nm, ms, lb, wd, kw) in enumerate(specs):
            wd = wd or auto
            V.append(card(nm, round(x, 1), y, round(wd, 1), h, z0 + i * 10, ms, lb, **kw)); x += wd + gap

    # ---- header + slicers (ids 0001-0004 reused)
    V.append(textbox("c1b2c3d4e5f6a7b80001", 0, 0, 1280, 72, 1000,
                     [[("Consultant Performance Intelligence", 20, True, NAVY)],
                      [("Portfolio Performance  |  Reporting Assurance  |  Accountability", 10, False, MUTED)]], bg=True))
    V.append(slicer("c1b2c3d4e5f6a7b80003", 520, 8, 190, 56, 3000, cref("DimConsultant", "Consultant_Name"), "Consultant",
                    single=True, filters=[measure_filter("f1b2c3d4e5f6a7b8f001", "KPI Assessments")]))
    V.append(slicer("c1b2c3d4e5f6a7b80002", 714, 8, 130, 56, 2000, cref("DimOperationArea", "Operating_Area"), "Operation Area", single=False))
    V.append(slicer("cpi22000000000000s05", 848, 8, 140, 56, 2100, cref("DimProject", "Department"), "Department", single=False))
    V.append(slicer("cpi22000000000000s06", 992, 8, 150, 56, 2200, cref("DimProject", "Contractor_Name"), "Contractor", single=False))
    V.append(slicer("c1b2c3d4e5f6a7b80004", 1146, 8, 128, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week",
                    single=True, preselect=WEEK))

    # ---- scope + provenance banner
    V.append(textbox("c8e7d4f6a2b903c1d057", X0, 76, 620, 46, 5000, [
        [("Sections A-E show the performance of PROJECTS assigned to the consultant - not a personal rating. ", 9, True, INK)],
        [("Section F covers the consultant's own reporting duties. Missing data is shown as a data state, never as poor performance.", 8, False, MUTED)]]))
    V.append(card("cpi22000000000000b01", 636, 76, 632, 46, 5100, "Data Provenance Status", "Data provenance",
                  value_size=10, value_color=AMBER_DK, label_size=8))

    # ---- A profile
    V.append(section("cpi22000000000000l0a", X0, 126, W, 5200, "A", "Consultant profile", "Who is the consultant and what do they cover?"))
    row(148, 74, [
        ("cpi22000000000000a01", "Consultant Display Name", "Consultant", 200, {"value_size": 13}),
        ("cpi22000000000000a02", "Consultant Company Display", "Company (supplementary)", 160, {"value_size": 11, "value_color": INK}),
        ("cpi22000000000000a03", "Consultant ID Display", "Consultant ID", 90, {"value_size": 11, "value_color": MUTED}),
        ("cpi22000000000000a04", "Assigned Projects", "Assigned projects", 110, {}),
        ("cpi22000000000000a05", "Projects Reporting", "Projects reporting", 110, {}),
        ("cpi22000000000000a06", "Operation Areas Covered", "Operation areas", 130, {"value_size": 12}),
        ("cpi22000000000000a07", "Departments Covered", "Departments", 100, {}),
        ("cpi22000000000000a08", "Reporting Week Display", "Reporting week", 110, {"value_size": 13}),
        ("cpi22000000000000a09", "Portfolio Reporting Status", "Portfolio reporting status", 214, {"value_size": 11, "value_color": INK}),
    ], 5300)

    # ---- B portfolio performance (cards 0021-0025 reused)
    V.append(section("cpi22000000000000l0b", X0, 228, W, 5500, "B", "Portfolio performance",
                     "How are the assigned projects performing this week?"))
    row(250, 78, [
        ("cpi22000000000000b11", "Portfolio Achievement (Project-Weighted)", "Portfolio achievement (project-weighted, provisional)", None, {}),
        ("c1b2c3d4e5f6a7b80021", "Current Week Achievement", "Achievement (KPI-weighted)", None, {}),
        ("c1b2c3d4e5f6a7b80022", "Week On Target Rate", "On target rate", None, {}),
        ("cpi22000000000000b14", "Week At Risk Rate", "At risk rate", None, {}),
        ("c1b2c3d4e5f6a7b80023", "Week Critical Rate", "Critical rate", None, {}),
        ("cpi22000000000000b16", "Week KPI Exception Rate", "KPI exception rate", None, {}),
        ("c1b2c3d4e5f6a7b80024", "Projects Requiring Attention", "Projects requiring attention", None, {}),
        ("c1b2c3d4e5f6a7b80025", "Like-for-Like Achievement Change (pp)", "Weekly change, like-for-like (pp)", None, {}),
        ("cpi22000000000000b19", "Performance Trend", "Performance trend", None, {"value_size": 13, "color_measure": "Performance Trend Color"}),
    ], 5600)
    V.append(textbox("cpi22000000000000n0b", X0, 330, W, 30, 5700, [[(
        "Rates = assessments in status / rated assessments (On Target + At Risk + Critical) for the selected week; Not Rated KPIs and missing values are excluded. "
        "Project-weighted = mean of project averages (each project counts once); KPI-weighted = mean of all rated KPI rows, as on the other pages. "
        "Achievement is not capped above 100%. Attention rule = existing DEMO thresholds (Critical rate >= 60% and achievement < 85%) - provisional, not approved policy.",
        8, False, MUTED)]]))

    # ---- management focus
    V.append(card("cpi22000000000000f01", X0, 364, W, 50, 5800, "Management Focus",
                  "Management focus - rule-based prompts restating measured facts (not an approved escalation policy)",
                  value_size=11, value_color=INK, label_size=8))

    # ---- D project portfolio (table id 0040 reused) - drill-through source
    V.append(section("cpi22000000000000l0d", X0, 420, W, 5900, "D", "Project portfolio",
                     "Which projects need attention?  Right-click a project > Drill through > Project & Contractor Performance"))
    V.append(table("c1b2c3d4e5f6a7b80040", X0, 442, W, 290, 6000,
        "Assigned projects - selected week (sorted by critical rate)",
        [(cref("DimProject", "Contract_No"), "Contract No."),
         (cref("DimProject", "Project_Name"), "Project"),
         (cref("DimProject", "Operating_Area"), "Area"),
         (cref("DimProject", "Department"), "Department"),
         (cref("DimProject", "Contractor_Name"), "Contractor"),
         (mref("Attention Status"), "Attention status"),
         (mref("Current Week Achievement"), "Achievement"),
         (mref("Week Critical Rate"), "Critical rate"),
         (mref("Week On Target Assessments"), "On target"),
         (mref("Week At Risk Assessments"), "At risk"),
         (mref("Week Critical Assessments"), "Critical"),
         (mref("Week KPI Exception Count"), "Exceptions"),
         (mref("Missing KPI Values"), "Missing values"),
         (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp, like-for-like)"),
         (mref("Performance Trend"), "Trend")],
        sort=(mref("Week Critical Rate"), "Descending"),
        filters=[measure_filter("cpi22f0000000000d001", "Week KPI Rows")],
        colors={"Measure.Attention Status": "Attention Status Color", "Measure.Performance Trend": "Performance Trend Color"}))

    # ---- E weekly intelligence (line chart id 0030 reused)
    V.append(section("cpi22000000000000l0e", X0, 740, W, 6100, "E", "Weekly performance intelligence",
                     "Which indicators are deteriorating, and is the change real or caused by data coverage?"))
    V.append(line_chart("c1b2c3d4e5f6a7b80030", X0, 762, 628, 246, 6200,
        "Weekly trend up to the selected week (DEMO history where Demo_Flag is set)",
        [("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY), ("Weekly Critical Rate Trend", "Critical rate", "#D92D20")]))
    e_cards = [("cpi22000000000000e01", "Previous Week Achievement", "Prior-week achievement"),
               ("cpi22000000000000e02", "Achievement Change (pp)", "Raw change (pp, all data)"),
               ("cpi22000000000000e03", "Like-for-Like Coverage %", "Like-for-like coverage"),
               ("cpi22000000000000e04", "Critical Movement", "Critical movement (count)"),
               ("cpi22000000000000e05", "Recurring Critical KPIs", "Recurring critical (2 wks)"),
               ("cpi22000000000000e06", "Critical Assessments (Prior Week)", "Critical, prior week"),
               ("cpi22000000000000e07", "Projects Improving", "Projects improving"),
               ("cpi22000000000000e08", "Projects Deteriorating", "Projects deteriorating")]
    for i, (nm, ms, lb) in enumerate(e_cards):
        cx, cy = 646 + (i % 2) * 154, 762 + (i // 2) * 62
        V.append(card(nm, cx, cy, 150, 58, 6300 + i * 10, ms, lb, value_size=16, label_size=8))
    V.append(table("cpi22000000000000t0e", 954, 762, 314, 246, 6400, "Indicators under pressure",
        [(cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"),
         (mref("Week Critical Assessments"), "Critical"),
         (mref("Critical Assessments (Prior Week)"), "Prior"),
         (mref("Critical Movement"), "Move")],
        sort=(mref("Week Critical Assessments"), "Descending"),
        filters=[measure_filter("cpi22f0000000000e001", "Week KPI Exception Count")], font=8))

    # ---- F reporting assurance
    V.append(section("cpi22000000000000l0f", X0, 1016, W, 6500, "F", "Reporting assurance (consultant duty)",
                     "Is the consultant submitting complete, timely and evidenced reports?"))
    row(1038, 78, [
        ("cpi22000000000000r01", "Week KPI Rows", "Exported KPI rows", None, {}),
        ("cpi22000000000000r02", "KPI Values Entered", "KPI values entered", None, {}),
        ("cpi22000000000000r03", "Missing KPI Values", "Missing KPI values", None, {}),
        ("cpi22000000000000r04", "KPI Value Completion %", "Value completion (exported rows)", None, {}),
        ("cpi22000000000000r05", "Submission Coverage Display", "Submission coverage", None, {"value_size": 11, "value_color": INK}),
        ("cpi22000000000000r06", "Input Completion Display", "Input completion (required inputs)", None, {"value_size": 11, "value_color": INK}),
        ("cpi22000000000000r07", "Evidence Completeness Display", "Evidence completeness", None, {"value_size": 11, "value_color": INK}),
        ("cpi22000000000000r08", "Locally Ready Display", "Locally validated (Ready)", None, {"value_size": 11, "value_color": INK}),
        ("cpi22000000000000r09", "Late Submissions Display", "Late submissions", None, {"value_size": 10, "value_color": INK}),
    ], 6600)
    V.append(textbox("cpi22000000000000n0f", X0, 1118, W, 30, 6700, [[(
        "First four cards: consultant Data_Export (connected) - denominator = exported KPI rows. Last five: governed Submission_Register (separate denominators: "
        "expected submissions / required inputs / required evidence). 'Source Not Connected' = register file not supplied. A filled KPI cell is never counted as evidence; "
        "submission timestamps are never inferred.", 8, False, MUTED)]]))

    # ---- C consultant comparison
    V.append(section("cpi22000000000000l0c", X0, 1154, W, 6800, "C", "Consultant comparison",
                     "How do portfolios compare?  Ignores the Consultant slicer; respects Area / Department / Contractor / Week. Click a row to focus the page."))
    V.append(table("cpi22000000000000c01", X0, 1176, W, 300, 6900,
        "Consultant portfolios - sorted by name, not ranked (read portfolio size and coverage before comparing)",
        [(cref("DimConsultant", "Consultant_Name"), "Consultant"),
         (mref("Assigned Projects"), "Projects"),
         (mref("Week Rated Assessments"), "Rated KPIs"),
         (mref("Rated Coverage %"), "Rated coverage"),
         (mref("Portfolio Achievement (Project-Weighted)"), "Achievement (project-wtd)"),
         (mref("Week On Target Rate"), "On target"),
         (mref("Week Critical Rate"), "Critical"),
         (mref("Week KPI Exception Rate"), "Exception rate"),
         (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"),
         (mref("Performance Trend"), "Trend"),
         (mref("KPI Value Completion %"), "Value completion"),
         (mref("Evidence Completeness Display"), "Evidence")],
        sort=(cref("DimConsultant", "Consultant_Name"), "Ascending"),
        filters=[measure_filter("cpi22f0000000000c001", "Week KPI Rows")],
        colors={"Measure.Performance Trend": "Performance Trend Color"}))

    # ---- G corrective actions + accountability (action table id 0050 reused, re-bound to week context)
    V.append(section("cpi22000000000000l0g", X0, 1484, W, 7000, "G", "Corrective actions & accountability",
                     "Are corrective actions being followed up, and what is the status of consultant accountability?"))
    V.append(table("c1b2c3d4e5f6a7b80050", X0, 1506, 760, 200, 7100,
        "Corrective actions recorded by the consultant - selected week (Closure_Status is source text; lifecycle not governed)",
        [(cref("FactKPI", "Contract_No"), "Contract"),
         (cref("FactKPI", "KPI_Code"), "KPI"),
         (cref("FactKPI", "Deficiency"), "Deficiency"),
         (cref("FactKPI", "Corrective_Action"), "Corrective action"),
         (cref("FactKPI", "Action_Owner"), "Owner"),
         (cref("FactKPI", "Due Date Display"), "Due"),
         (cref("FactKPI", "Closure_Status"), "Closure status (source)")],
        filters=ORIGINAL_ACTION_FILTERS, font=8))
    V.append(textbox("cpi22000000000000g01", 778, 1506, 490, 44, 7200, [
        [("Consultant Accountability Framework - Governance Pending", 11, True, NAVY)],
        [("No individual consultant score is calculated. Weights below are stakeholder proposals awaiting approval of methodology, attribution, evidence and appeal rules.", 8, False, MUTED)]]))
    V.append(table("cpi22000000000000g02", 778, 1552, 490, 154, 7300, None,
        [(cref("AccountabilityFramework", "Evaluation_Dimension"), "Evaluation dimension"),
         (cref("AccountabilityFramework", "Proposed_Weight"), "Proposed weight"),
         (cref("AccountabilityFramework", "Data_Availability"), "Data"),
         (cref("AccountabilityFramework", "Current_Evidence_Basis"), "Current evidence basis")],
        sort=(cref("AccountabilityFramework", "Evaluation_Dimension"), "Ascending"), font=8))

    for v in V: write_visual(CPI, v)

    # ---- page: taller canvas (scroll), interactions
    pj = load(os.path.join(PAGES, CPI, "page.json"))
    pj["displayOption"] = "FitToWidth"
    pj["height"] = 1720
    pj["visualInteractions"] = [
        # Comparison table must show ALL consultants in scope, so the Consultant slicer does not filter it.
        {"source": "c1b2c3d4e5f6a7b80003", "target": "cpi22000000000000c01", "type": "NoFilter"},
        # The framework reference table is static; nothing should cross-highlight it.
        {"source": "cpi22000000000000c01", "target": "cpi22000000000000g02", "type": "NoFilter"},
        {"source": "c1b2c3d4e5f6a7b80040", "target": "cpi22000000000000g02", "type": "NoFilter"},
    ]
    save(os.path.join(PAGES, CPI, "page.json"), pj)
    return len(V)

# ================================================================ 2. Project page: drill-through target
def build_project_drillthrough():
    pj_path = os.path.join(PAGES, PRJ, "page.json")
    pj = load(pj_path)
    fld = cref("DimProject", "Contract_No")
    pj["filterConfig"] = {"filters": [{"name": "cpi22dt0000000000f01", "field": fld, "type": "Categorical", "howCreated": "Drillthrough"}]}
    pj["pageBinding"] = {"name": "cpi22dt0000000000b01", "type": "Drillthrough",
                         "parameters": [{"name": "cpi22dt0000000000p01", "boundFilter": "cpi22dt0000000000f01", "fieldExpr": fld}]}
    save(pj_path, pj)
    write_visual(PRJ, back_button("cpi22dt0000000000k01", 572, 14, 44, 36, 4500))
    # Clear the stored Operation Area = 'EOA' preset: with drill-through it would blank any non-EOA project.
    sp = os.path.join(PAGES, PRJ, "visuals", "f1b2c3d4e5f6a7b80002", "visual.json")
    v = load(sp); v["visual"]["objects"].pop("general", None); save(sp, v)

# ================================================================ 3. harmonise week selection
def harmonise_weeks():
    changed = []
    for f in glob.glob(os.path.join(PAGES, "*", "visuals", "*", "visual.json")):
        page = f.split(os.sep)[-4]
        pjv = load(os.path.join(PAGES, page, "page.json"))
        if pjv.get("visibility") == "HiddenInViewMode":
            continue                                   # scratch / QA pages untouched
        v = load(f)
        if v["visual"].get("visualType") != "slicer": continue
        if '"Week_Label"' not in json.dumps(v["visual"].get("query", {})): continue
        g = v["visual"].get("objects", {}).get("general")
        if not g: continue
        vals = g[0]["properties"]["filter"]["filter"]["Where"][0]["Condition"]["In"]["Values"]
        old = vals[0][0]["Literal"]["Value"]
        if old != f"'{WEEK}'":
            vals[:] = [[{"Literal": {"Value": f"'{WEEK}'"}}]]
            save(f, v); changed.append((pjv["displayName"], old))
    return changed

# ================================================================ 4. Model Assurance: entity governance checks
def build_model_assurance():
    pj_path = os.path.join(PAGES, MAP, "page.json")
    pj = load(pj_path); pj["height"] = max(pj["height"], 950); pj["displayOption"] = "FitToWidth"; save(pj_path, pj)
    V = [textbox("cpi22ma000000000l001", 10, 722, 1260, 26, 3100,
                 [[("D · Entity & Reporting-Assurance Governance (CPI v2.2)  ", 11, True, NAVY),
                   ("Expected prototype baseline: 20 consultants, 99 projects, 12 contractors. Conflict counts must be 0.", 9, False, MUTED)]])]
    checks = ["Distinct Consultant IDs", "Distinct Projects", "Distinct Contractors", "DimConsultant Duplicate Keys",
              "Consultant Name Conflicts", "Project Attribute Conflicts", "Projects With Multiple Consultants",
              "FactKPI Rows Without Consultant Key", "Consultants Without Master Record", "Consultant Master Name Mismatches",
              "Submission Register Duplicate Rows", "Submission Register Connected"]
    for i, m in enumerate(checks):
        x = 10 + (i % 6) * 211; y = 752 + (i // 6) * 96
        V.append(card(f"cpi22ma000000000c{i:03d}", x, y, 202, 88, 3200 + i * 10, m, m, value_size=20))
    for v in V: write_visual(MAP, v)

# ================================================================ 5. Executive Overview card overlap (v2.1 defect)
EXO = "845358614650a1624700"
def fix_exec_overview_cards():
    """Row-1 KPI cards (y=69, h=108) overlapped row-2 cards (y=155) by 22 px. Height only -> 84."""
    fixed = []
    for vid in ["ef0aa266aaac2ab0baa3", "ab1aa4cc99330882c8ce", "f4a5b6c7d8e9f0a1b2dd", "2af2721ea869ffebdfc3", "d8e9f0a1b2c3d4e5f6bb"]:
        f = os.path.join(PAGES, EXO, "visuals", vid, "visual.json")
        v = load(f)
        if v["position"]["y"] + v["position"]["height"] > 155:
            v["position"]["height"] = 84; save(f, v); fixed.append(vid)
    return fixed

# ================================================================ 6. Model Assurance: source health (v2.3 portability)
def build_source_health_section():
    pj_path = os.path.join(PAGES, MAP, "page.json")
    pj = load(pj_path); pj["height"] = 1220; save(pj_path, pj)
    V = [textbox("cpi23ma000000000l001", 10, 952, 1260, 26, 4100,
                 [[("E \u00b7 Source Health (v2.3 portability)  ", 11, True, NAVY),
                   ("Resolved from the single parameter pDataRoot. Every Required row must be OK before any figure is trusted.", 9, False, MUTED)]]),
         card("cpi23ma000000000c001", 10, 982, 202, 88, 4200, "Required Sources Not OK", "Required sources not OK (must be 0)", value_size=20),
         table("cpi23ma000000000t001", 222, 982, 1048, 230, 4300, "Source_Health - expected location, status and schema detail",
               [(cref("Source_Health", "Check_Order"), "#"), (cref("Source_Health", "Source"), "Source"),
                (cref("Source_Health", "Requirement"), "Requirement"), (cref("Source_Health", "Status"), "Status"),
                (cref("Source_Health", "Expected_Location"), "Expected location"), (cref("Source_Health", "Detail"), "Detail")],
               sort=(cref("Source_Health", "Check_Order"), "Ascending"), font=8)]
    for v in V: write_visual(MAP, v)

if __name__ == "__main__":
    n = build_cpi()
    build_project_drillthrough()
    ch = harmonise_weeks()
    build_model_assurance()
    print("exec overview cards resized:", fix_exec_overview_cards())
    build_source_health_section()
    print(f"CPI visuals written: {n}")
    print("week slicers harmonised:", ch)
