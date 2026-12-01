"""V2.3 Executive Experience builder.

Transforms every report page EXCEPT the frozen Consultant Performance Intelligence page.
Hard guard: any write or delete whose path contains the Consultant page id raises immediately.
Reuses the visual factories of build_cpi_page.py (imported, never executed).

    python3 tools/build_exec_pages.py
"""
import json, os, shutil, glob, copy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cpi_page as F   # factories only; its __main__ (which rebuilds the CPI page) is NOT run

PAGES = F.PAGES
FROZEN = "a91c7e26b53d405fb183"            # Consultant Performance Intelligence - read only
EXO, OAP, PRJ, RSK, MAP, KGV = ("845358614650a1624700", "1d14f92274e72e0e1204", "c162e60030ed50058770",
                                "c4f21cceb79835b9c77e", "b3e7f1a2c4d5e6f708192a", "e2e87abe0a37b616f881")
NAVY, MUTED, INK, AMBER_DK = F.NAVY, F.MUTED, F.INK, F.AMBER_DK
GREEN, AMBER, RED, GREY, LGREY = "#12B76A", "#F79009", "#D92D20", "#98A2B3", "#D0D5DD"
X0, W, WEEK = 12, 1256, F.WEEK
mref, cref, lit, b, d, s, col = F.mref, F.cref, F.lit, F.b, F.d, F.s, F.col

def guard(path):
    if FROZEN in os.path.abspath(path):
        raise SystemExit(f"REFUSED: write into frozen Consultant page: {path}")

def write_visual(page, v):
    p = os.path.join(PAGES, page, "visuals", v["name"]); guard(p)
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, "visual.json"), "w", encoding="utf-8") as fh:
        json.dump(v, fh, indent=2, ensure_ascii=False); fh.write("\n")

def save_page(page, pj):
    p = os.path.join(PAGES, page, "page.json"); guard(p); F.save(p, pj)

def load_visual(page, vid):
    return F.load(os.path.join(PAGES, page, "visuals", vid, "visual.json"))

def prune(page, keep):
    """Delete visuals of a (non-frozen) page that are not part of the new design."""
    removed = []
    for dpath in glob.glob(os.path.join(PAGES, page, "visuals", "*")):
        guard(dpath)
        if os.path.basename(dpath) not in keep:
            shutil.rmtree(dpath); removed.append(os.path.basename(dpath))
    return removed

def vid(code, n):
    base = f"x23{code}"
    return base + str(n).zfill(20 - len(base))

# ---------------------------------------------------------------- additional factories
def chart_objects(series, legend):
    return {"labels": [{"properties": {"show": b(True), "color": col(INK)}}],
            "dataPoint": [{"properties": {"fill": col(hx)}, "selector": {"metadata": f"Measure.{m}"}} for m, _, hx in series],
            "valueAxis": [{"properties": {"show": b(False), "gridlineShow": b(False), "showAxisTitle": b(False)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": b(False), "fontSize": d(9)}}],
            "legend": [{"properties": {"show": b(legend)}}]}

def bar(name, x, y, w, h, z, title, category, series, sort_desc=True, vtype="clusteredBarChart"):
    q = {"queryState": {"Category": {"projections": [F.proj(category)]},
                        "Y": {"projections": [F.proj(mref(m), dn) for m, dn, _ in series]}}}
    if sort_desc:
        q["sortDefinition"] = {"sort": [{"field": mref(series[0][0]), "direction": "Descending"}], "isDefaultSort": False}
    else:
        q["sortDefinition"] = {"sort": [{"field": category, "direction": "Ascending"}], "isDefaultSort": False}
    return F.container(name, x, y, w, h, z, {"visualType": vtype, "query": q,
                       "objects": chart_objects(series, len(series) > 1),
                       "visualContainerObjects": F.container_chrome(title), "drillFilterOtherVisuals": True})

def stacked100(name, x, y, w, h, z, title, category, series):
    return bar(name, x, y, w, h, z, title, category, series, sort_desc=False, vtype="hundredPercentStackedBarChart")

def line(name, x, y, w, h, z, title, series, by=None):
    v = F.line_chart(name, x, y, w, h, z, title, series)
    if by is not None:   # one line per category value (e.g. Operation Area); colours from theme
        v["visual"]["query"]["queryState"]["Series"] = {"projections": [F.proj(by)]}
        v["visual"]["objects"].pop("dataPoint", None)
    return v

def matrix(name, x, y, w, h, z, title, rows, values, colors=None):
    vals = [{"properties": {"fontSize": d(9)}}]
    for qr, cm in (colors or {}).items():
        vals.append({"properties": {"fontColor": F.measure_color(cm)},
                     "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": qr}})
    objects = {"columnHeaders": [{"properties": {"fontColor": col(NAVY), "bold": b(True), "wordWrap": b(True), "fontSize": d(9)}}],
               "values": vals}
    q = {"queryState": {"Rows": {"projections": [F.proj(f, dn) for f, dn in rows]},
                        "Values": {"projections": [F.proj(mref(m), dn) for m, dn in values]}}}
    return F.container(name, x, y, w, h, z, {"visualType": "pivotTable", "query": q, "objects": objects,
                       "visualContainerObjects": F.container_chrome(title), "drillFilterOtherVisuals": True})

def navigator(name):
    return F.container(name, X0, 76, W, 34, 900, {"visualType": "pageNavigator",
                       "visualContainerObjects": {"background": [{"properties": {"show": b(False)}}]},
                       "drillFilterOtherVisuals": True})

def header(name, title, subtitle):
    return F.textbox(name, 0, 0, 1280, 72, 1000, [[(title, 20, True, NAVY)], [(subtitle, 10, False, MUTED)]], bg=True)

def note(name, x, y, w, h, z, text, size=8, color=MUTED, bold=False):
    return F.textbox(name, x, y, w, h, z, [[(text, size, bold, color)]])

def card_row(V, y, h, specs, z0, x0=X0, width=W, gap=4):
    """specs: (name, measure, label, width|None, kwargs)"""
    fixed = sum(sp[3] for sp in specs if sp[3]); n_auto = sum(1 for sp in specs if not sp[3])
    auto = (width - gap * (len(specs) - 1) - fixed) / n_auto if n_auto else 0
    x = x0
    for i, (nm, ms, lb, wd, kw) in enumerate(specs):
        wd = wd or auto
        V.append(F.card(nm, round(x, 1), y, round(wd, 1), h, z0 + i * 10, ms, lb, **kw)); x += wd + gap

def kpi_with_context(V, y, specs, z0, code):
    """Executive KPI tiles: value card (metric, value, status colour) + context card (comparison / trend / significance)."""
    n = len(specs); gap = 4; wd = (W - gap * (n - 1)) / n
    for i, (vid_main, measure, label, ctx_measure, ctx_label, kw) in enumerate(specs):
        x = round(X0 + i * (wd + gap), 1)
        V.append(F.card(vid_main, x, y, round(wd, 1), 74, z0 + i * 10, measure, label, **kw))
        V.append(F.card(vid(code + "x", i), x, y + 76, round(wd, 1), 36, z0 + 5 + i * 10, ctx_measure, ctx_label,
                        value_size=8, value_color=MUTED, label_size=7))

def week_slicer(name, x, w):
    return F.slicer(name, x, 8, w, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=WEEK)

def provenance(name, x, y, w):
    return F.card(name, x, y, w, 44, 1100, "Data Provenance Status", "Data provenance", value_size=9, value_color=AMBER_DK, label_size=8)

def tbl(*a, **k): return F.table(*a, **k)
WKR = lambda fid: [F.measure_filter(fid, "Week KPI Rows")]

# ================================================================ 1. EXECUTIVE OVERVIEW -> Executive Command Center
def executive():
    V = [header("f573837c974492b12565", "Executive Command Center",
                "HSSE portfolio performance  |  trend  |  regional drivers  |  risk exposure  |  decisions required - selected week"),
         F.slicer("5fba03cd4c71911b4e36", 946, 8, 160, 56, 3000, cref("DimOperationArea", "Operating_Area"), "Operation Area", single=False),
         week_slicer("8af12ebd41d80228c716", 1110, 164),
         navigator(vid("exnav", 1)),
         F.card(vid("exhdl", 1), X0, 116, 832, 44, 1100, "Portfolio Status Headline", "Executive signal", value_size=11, value_color=NAVY, label_size=8),
         provenance(vid("exprv", 1), 848, 116, 420),
         F.section(vid("exlbl", 1), X0, 166, W, 1200, "A", "Executive situation", "What is the current HSSE performance, and is it improving?")]
    kpi_with_context(V, 188, [
        ("ef0aa266aaac2ab0baa3", "Current Week Achievement", "Achievement (KPI-weighted)", "Ctx Achievement", "vs prior week", {}),
        ("f4a5b6c7d8e9f0a1b2dd", "Like-for-Like Achievement Change (pp)", "Weekly change, like-for-like (pp)", "Ctx Change", "comparability",
         {"color_measure": "Performance Trend Color"}),
        ("2af2721ea869ffebdfc3", "YTD Average Achievement", "YTD achievement", "Ctx YTD", "period", {}),
        ("ab1aa4cc99330882c8ce", "Week On Target Rate", "On target rate", "Ctx On Target", "basis", {}),
        ("9d56cd1650182a3ca097", "Week Critical Rate", "Critical rate", "Ctx Critical", "movement", {}),
        ("b6c7d8e9f0a1b2c3d4ff", "Week KPI Exception Rate", "Exception rate (at risk + critical)", "Ctx Exceptions", "count", {}),
        ("d8e9f0a1b2c3d4e5f6bb", "Projects Requiring Attention", "Projects requiring attention", "Ctx Attention", "scope", {}),
        ("dbdb78b40920e57a3c60", "Rated Coverage %", "Rated coverage", "Ctx Coverage", "evidence base", {}),
    ], 1300, "exa")
    V += [F.section(vid("exlbl", 2), X0, 308, W, 1400, "B", "Portfolio health", "How is performance distributed, where is it heading, and how complete is the evidence?"),
          stacked100(vid("exstk", 1), X0, 330, 500, 250, 1500, "Assessment status mix by Operation Area (100%, selected week)",
                     cref("DimOperationArea", "Operating_Area"),
                     [("Week On Target Assessments", "On target", GREEN), ("Week At Risk Assessments", "At risk", AMBER),
                      ("Week Critical Assessments", "Critical", RED), ("Week Not Rated Assessments", "Not rated (governance)", GREY),
                      ("Week Unassessed Assessments", "No assessment (missing value/target)", LGREY)]),
          line("bad4763dce1746a1b25d", 520, 330, 480, 250, 1600, "Portfolio trend up to the selected week",
               [("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY), ("Weekly Critical Rate Trend", "Critical rate", RED)])]
    for i, (m_, lb) in enumerate([("Reporting Coverage %", "Projects reporting (of assigned)"), ("Not Rated Share", "Not rated share (governance)"),
                                  ("Unassessed Share", "No-assessment share (missing data)"), ("Required Sources Not OK", "Required sources not OK")]):
        V.append(F.card(vid("excov", i), 1008, 330 + i * 63, 260, 59, 1700 + i * 10, m_, lb, value_size=16, label_size=8))
    V += [F.section(vid("exlbl", 3), X0, 588, W, 1800, "C", "Operation Area intelligence", "Which areas drive the result, and where is critical exposure concentrated?"),
          tbl("e0a2b3c4d5e6f7a80004", X0, 610, 828, 230, 1900, "Area scorecard - normalised rates (areas differ in project count)",
              [(cref("DimOperationArea", "Operating_Area"), "Area"), (mref("Assigned Projects"), "Projects"),
               (mref("Portfolio Achievement (Project-Weighted)"), "Achievement (project-wtd)"), (mref("Week On Target Rate"), "On target"),
               (mref("Week Critical Rate"), "Critical"), (mref("Week KPI Exception Rate"), "Exception rate"),
               (mref("Attention Share of Projects"), "Projects needing attention"), (mref("Reporting Coverage %"), "Reporting coverage"),
               (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"), (mref("Performance Trend"), "Trend")],
              sort=(cref("DimOperationArea", "Operating_Area"), "Ascending"), filters=WKR("x23exf0000000000c001"),
              colors={"Measure.Performance Trend": "Performance Trend Color"}),
          bar("e0a2b3c4d5e6f7a80002", 848, 610, 420, 230, 2000, "Share of critical exposure by area (selected week)",
              cref("DimOperationArea", "Operating_Area"), [("Share of Critical Exposure", "Share of critical assessments", RED)]),
          F.section(vid("exlbl", 4), X0, 848, W, 2100, "D", "Executive attention",
                    "Which projects need management attention now?  Right-click a project > Drill through > Project & Contractor Performance"),
          tbl("e0a2b3c4d5e6f7a80003", X0, 870, 880, 300, 2200, "Priority projects - sorted by critical rate (selected week)",
              [(cref("DimProject", "Contract_No"), "Contract No."), (cref("DimProject", "Project_Name"), "Project"),
               (cref("DimProject", "Operating_Area"), "Area"), (cref("DimProject", "Contractor_Name"), "Contractor"),
               (mref("Attention Status"), "Attention"), (mref("Current Week Achievement"), "Achievement"),
               (mref("Week Critical Rate"), "Critical rate"), (mref("Recurring Critical KPIs"), "Recurring critical"),
               (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"), (mref("Performance Trend"), "Trend")],
              sort=(mref("Week Critical Rate"), "Descending"), filters=WKR("x23exf0000000000d001"),
              colors={"Measure.Attention Status": "Attention Status Color", "Measure.Performance Trend": "Performance Trend Color"})]
    rc = [("Newly Critical KPIs", "Newly critical KPIs"), ("Recurring Critical KPIs", "Recurring critical (2+ wks)"),
          ("Persistently Critical KPIs (3+ Weeks)", "Persistent critical (3+ wks)"), ("Resolved Critical KPIs", "Resolved critical"),
          ("Status Deteriorated Assessments", "Status deteriorated"), ("Projects Deteriorating", "Projects deteriorating")]
    for i, (m_, lb) in enumerate(rc):
        V.append(F.card(vid("exrec", i), 900 + (i % 2) * 186, 870 + (i // 2) * 102, 182, 98, 2300 + i * 10, m_, lb, value_size=20, label_size=8))
    V += [F.section(vid("exlbl", 5), X0, 1178, W, 2400, "E", "Decision support", "What should management review this week?"),
          F.card(vid("exfoc", 1), X0, 1200, W, 56, 2500, "Management Focus",
                 "Analytical recommendations - derived from measured facts; NOT recorded management decisions", value_size=11, value_color=INK, label_size=8),
          note(vid("exnte", 1), X0, 1260, W, 36, 2600,
               "Rates = status count / rated assessments, selected week. Like-for-like change compares only KPIs rated in both weeks. Not-rated and missing values are "
               "neutral data states, never counted as failure. Attention rule and portfolio aggregation are PROVISIONAL (governance decisions pending).")]
    keep = {v["name"] for v in V}; removed = prune(EXO, keep)
    for v in V: write_visual(EXO, v)
    pj = F.load(os.path.join(PAGES, EXO, "page.json")); pj["displayOption"] = "FitToWidth"; pj["height"] = 1300
    pj["visualInteractions"] = []
    save_page(EXO, pj)
    return len(V), removed

# ================================================================ 2. OPERATION AREA -> Regional Performance Intelligence
def regional():
    AREA = cref("DimOperationArea", "Operating_Area")
    s1 = load_visual(OAP, "a0c1e2000000000000s1")           # keeps the intentional focus-area preset (COA)
    s1["position"].update({"x": 946, "y": 8, "width": 160, "height": 56})
    s1["visual"]["objects"]["header"] = [{"properties": {"text": s("Focus area (sections D-E)"), "bold": b(True)}}]
    V = [header("a0c1e2000000000000h1", "Regional Performance Intelligence",
                "COA  |  EOA  |  SOA  |  WOA - normalised comparison, trends, risk concentration and drill-down"),
         s1, week_slicer("a0c1e2000000000000s2", 1110, 164), navigator(vid("oanav", 1)),
         note(vid("oaban", 1), X0, 116, 832, 44, 1100,
              "Sections A-C compare ALL four areas and ignore the Focus-area slicer. Sections D-E analyse the focus area (default COA - intentional preset). "
              "Comparisons use rates per rated assessment and per project, so areas with more projects are not favoured.", size=9, color=INK),
         provenance(vid("oaprv", 1), 848, 116, 420),
         F.section(vid("oalbl", 1), X0, 166, W, 1200, "A", "Regional performance profile", "How does each area perform on a like-for-like basis?"),
         tbl(vid("oasco", 1), X0, 188, W, 170, 1300, "Area scorecard (selected week)",
             [(AREA, "Area"), (mref("Assigned Projects"), "Active projects"), (mref("Reporting Coverage %"), "Reporting coverage"),
              (mref("Portfolio Achievement (Project-Weighted)"), "Achievement (project-wtd)"), (mref("Current Week Achievement"), "Achievement (KPI-wtd)"),
              (mref("Week On Target Rate"), "On target"), (mref("Week Critical Rate"), "Critical"), (mref("Week KPI Exception Rate"), "Exception rate"),
              (mref("Attention Share of Projects"), "Projects needing attention"), (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"),
              (mref("Performance Trend"), "Trend")],
             sort=(AREA, "Ascending"), filters=WKR("x23oaf0000000000a001"), colors={"Measure.Performance Trend": "Performance Trend Color"}),
         F.section(vid("oalbl", 2), X0, 366, W, 1400, "B", "Regional comparison", "Which area leads or lags on each normalised dimension?")]
    bw = (W - 3 * 8) / 4
    for i, (vid_, m_, dn, hx, t) in enumerate([
            (vid("oabar", 1), "Portfolio Achievement (Project-Weighted)", "Achievement", NAVY, "Achievement (project-weighted, provisional)"),
            ("a0c1e2000000000000b1", "Week On Target Rate", "On target", GREEN, "On target rate"),
            (vid("oabar", 3), "Week Critical Rate", "Critical", RED, "Critical rate"),
            ("a0c1e2000000000000b2", "Week KPI Exception Rate", "Exceptions", AMBER, "Exception rate (at risk + critical)")]):
        V.append(bar(vid_, round(X0 + i * (bw + 8), 1), 388, round(bw, 1), 210, 1500 + i * 10, t, AREA, [(m_, dn, hx)]))
    V += [F.section(vid("oalbl", 3), X0, 606, W, 1600, "C", "Regional trends", "Which areas are improving or deteriorating over time?"),
          line("a0c1e2000000000000t1", X0, 628, 624, 240, 1700, "Achievement trend by area (KPI-weighted)",
               [("Weekly Achievement Trend", "Achievement", NAVY)], by=AREA),
          line(vid("oatrd", 2), 644, 628, 624, 240, 1710, "Critical-rate trend by area",
               [("Weekly Critical Rate Trend", "Critical rate", RED)], by=AREA),
          F.section(vid("oalbl", 4), X0, 876, W, 1800, "D", "Risk concentration - focus area",
                    "Which departments, KPI groups and projects drive under-performance in the focus area?"),
          tbl(vid("oadep", 1), X0, 898, 410, 250, 1900, "Departments",
              [(cref("DimProject", "Department"), "Department"), (mref("Assigned Projects"), "Projects"),
               (mref("Current Week Achievement"), "Achievement"), (mref("Week Critical Rate"), "Critical"),
               (mref("Share of Critical Exposure"), "Share of critical")],
              sort=(mref("Share of Critical Exposure"), "Descending"), filters=WKR("x23oaf0000000000d001")),
          bar(vid("oadom", 1), 430, 898, 410, 250, 1910, "KPI groups (domains) - exceptions",
              cref("DimKPI", "KPI_Domain"), [("Week Critical Assessments", "Critical", RED), ("Week At Risk Assessments", "At risk", AMBER)]),
          tbl("a0c1e2000000000000p1", 848, 898, 420, 250, 1920, "Projects (drill through to project detail)",
              [(cref("DimProject", "Contract_No"), "Contract"), (cref("DimProject", "Project_Name"), "Project"),
               (mref("Week Critical Rate"), "Critical"), (mref("Attention Status"), "Attention")],
              sort=(mref("Week Critical Rate"), "Descending"), filters=WKR("x23oaf0000000000d002"),
              colors={"Measure.Attention Status": "Attention Status Color"}),
          F.section(vid("oalbl", 5), X0, 1156, W, 2000, "E", "Regional drill-down",
                    "Expand Area > Department > Project > KPI (use the +/- buttons or the drill-down arrows)"),
          matrix(vid("oamtx", 1), X0, 1178, W, 300, 2100, "Operation Area > Department > Project > KPI (selected week)",
                 [(AREA, "Area"), (cref("DimProject", "Department"), "Department"), (cref("DimProject", "Project_Name"), "Project"),
                  (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI")],
                 [("Current Week Achievement", "Achievement"), ("Week Critical Rate", "Critical rate"),
                  ("Week KPI Exception Count", "Exceptions"), ("Week Critical Assessments", "Critical")])]
    keep = {v["name"] for v in V}; removed = prune(OAP, keep)
    for v in V: write_visual(OAP, v)
    pj = F.load(os.path.join(PAGES, OAP, "page.json")); pj["displayOption"] = "FitToWidth"; pj["height"] = 1490
    cmp_targets = [vid("oasco", 1), vid("oabar", 1), "a0c1e2000000000000b1", vid("oabar", 3), "a0c1e2000000000000b2",
                   "a0c1e2000000000000t1", vid("oatrd", 2)]
    # The focus-area slicer deliberately does NOT filter the all-area comparison visuals (v2.1 intent, extended).
    pj["visualInteractions"] = [{"source": "a0c1e2000000000000s1", "target": t, "type": "NoFilter"} for t in cmp_targets]
    save_page(OAP, pj)
    return len(V), removed

# ================================================================ 3. PROJECT & CONTRACTOR -> Project Performance Intelligence
def project():
    keep_as_is = ["f1b2c3d4e5f6a7b80002", "f1b2c3d4e5f6a7b80003", "cpi22dt0000000000k01"]   # area & project slicers, Back button
    V = [header("f1b2c3d4e5f6a7b80001", "Project Performance Intelligence",
                "Drill-through on Contract No.  |  profile, health, diagnostics, recurrence, follow-up"),
         F.slicer("f1b2c3d4e5f6a7b80004", 1080, 8, 194, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=WEEK),
         navigator(vid("prnav", 1)),
         F.card(vid("prfoc", 1), X0, 116, 832, 44, 1100, "Project Display", "Project in focus", value_size=12, value_color=NAVY, label_size=8),
         provenance(vid("prprv", 1), 848, 116, 420),
         F.section(vid("prlbl", 1), X0, 166, W, 1200, "A", "Project profile", "Who is responsible, and where does the project sit?")]
    card_row(V, 188, 64, [
        (vid("prpro", 1), "Project Contract Display", "Contract No.", 150, {"value_size": 12}),
        (vid("prpro", 2), "Project Contractor Display", "Contractor (company)", None, {"value_size": 11, "value_color": INK}),
        (vid("prpro", 3), "Project Consultant Display", "Consultant (person)", None, {"value_size": 11, "value_color": INK}),
        (vid("prpro", 4), "Project Area Display", "Operation Area", 110, {"value_size": 12}),
        (vid("prpro", 5), "Project Department Display", "Department", 170, {"value_size": 11, "value_color": INK}),
        (vid("prpro", 6), "Portfolio Reporting Status", "Reporting status (project status not in source)", 300, {"value_size": 10, "value_color": INK})], 1300)
    V.append(F.section(vid("prlbl", 2), X0, 260, W, 1400, "B", "Project health", "How is the project performing this week?"))
    card_row(V, 282, 76, [
        ("f1b2c3d4e5f6a7b80021", "Current Week Achievement", "Achievement (KPI-weighted)", None, {}),
        ("f1b2c3d4e5f6a7b80022", "Week On Target Assessments", "On target assessments", None, {}),
        ("f1b2c3d4e5f6a7b80023", "Week At Risk Assessments", "At risk assessments", None, {}),
        ("f1b2c3d4e5f6a7b80024", "Week Critical Assessments", "Critical assessments", None, {}),
        (vid("prhlt", 5), "Week KPI Exception Rate", "Exception rate", None, {}),
        ("f1b2c3d4e5f6a7b80025", "Like-for-Like Achievement Change (pp)", "Weekly change, like-for-like (pp)", None, {"color_measure": "Performance Trend Color"}),
        (vid("prhlt", 7), "Performance Trend", "Trend", None, {"value_size": 13, "color_measure": "Performance Trend Color"})], 1500)
    V += [F.section(vid("prlbl", 3), X0, 366, W, 1600, "C", "KPI diagnostics & recurrence",
                    "Which KPI groups drive the deviation, and is it isolated or recurring?"),
          bar(vid("prdom", 1), X0, 388, 620, 250, 1700, "Exceptions by KPI group (domain), selected week",
              cref("DimKPI", "KPI_Domain"), [("Week Critical Assessments", "Critical", RED), ("Week At Risk Assessments", "At risk", AMBER)])]
    for i, (m_, lb) in enumerate([("Newly Critical KPIs", "Newly critical"), ("Recurring Critical KPIs", "Recurring critical (2+ wks)"),
                                  ("Persistently Critical KPIs (3+ Weeks)", "Persistent critical (3+ wks)"), ("Resolved Critical KPIs", "Resolved critical"),
                                  ("Status Deteriorated Assessments", "Status deteriorated"), ("Status Improved Assessments", "Status improved")]):
        V.append(F.card(vid("prrec", i), 640 + (i % 3) * 210, 388 + (i // 3) * 127, 206, 123, 1800 + i * 10, m_, lb, value_size=22, label_size=9))
    V += [F.section(vid("prlbl", 4), X0, 646, W, 1900, "D", "Performance history", "What is the trend up to the selected week?"),
          line("f1b2c3d4e5f6a7b80030", X0, 668, W, 220, 2000, "Achievement and critical-rate trend (project scope)",
               [("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY), ("Weekly Critical Rate Trend", "Critical rate", RED)]),
          F.section(vid("prlbl", 5), X0, 896, W, 2100, "E", "Priority KPI deviations",
                    "Which indicators require follow-up, and for how long have they been critical?"),
          tbl("f1b2c3d4e5f6a7b80040", X0, 918, W, 300, 2200, "At-risk and critical KPIs - selected week (recurrence needs one project in focus)",
              [(cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (cref("DimKPI", "KPI_Domain"), "Group"),
               (mref("Week KPI Value (Avg)"), "Value"), (mref("Week KPI Target (Avg)"), "Target"), (mref("Current Week Achievement"), "Achievement"),
               (mref("Week Critical Assessments"), "Critical"), (mref("Week At Risk Assessments"), "At risk"),
               (mref("Exception Recurrence Class"), "Recurrence"), (mref("Critical Streak (Weeks)"), "Critical streak (wks)")],
              sort=(mref("Current Week Achievement"), "Ascending"), filters=[F.measure_filter("x23prf0000000000e001", "Week KPI Exception Count")],
              colors={"Measure.Exception Recurrence Class": "Exception Recurrence Color"}),
          F.section(vid("prlbl", 6), X0, 1226, W, 2300, "F", "Follow-up", "Which deficiencies and corrective actions are open?"),
          tbl("f1b2c3d4e5f6a7b80050", X0, 1248, W, 200, 2400,
              "Deficiencies & corrective actions - selected week (Closure status is consultant source text; lifecycle not governed)",
              [(cref("FactKPI", "KPI_Code"), "KPI"), (cref("FactKPI", "Deficiency"), "Deficiency"),
               (cref("FactKPI", "Corrective_Action"), "Corrective action"), (cref("FactKPI", "Action_Owner"), "Owner"),
               (cref("FactKPI", "Due Date Display"), "Due"), (cref("FactKPI", "Closure_Status"), "Closure status (source)")],
              filters=load_visual(PRJ, "f1b2c3d4e5f6a7b80050").get("filterConfig", {}).get("filters"), font=8)]
    keep = {v["name"] for v in V} | set(keep_as_is); removed = prune(PRJ, keep)
    for v in V: write_visual(PRJ, v)
    pj = F.load(os.path.join(PAGES, PRJ, "page.json"))
    assert pj.get("pageBinding", {}).get("type") == "Drillthrough"      # drill-through binding preserved untouched
    pj["displayOption"] = "FitToWidth"; pj["height"] = 1460; pj["visualInteractions"] = []
    save_page(PRJ, pj)
    return len(V) + len(keep_as_is), removed

# ================================================================ 4. RISK & EXCEPTIONS -> Management Escalation
def risk():
    keep_as_is = ["c4f21cce0000000000s1", "c4f21cce0000000000s2", "c4f21cce0000000000s3"]   # consultant, area, project slicers
    V = [header("c4f21cce0000000000h1", "Risk & Exception Intelligence",
                "Management escalation - operational KPI exceptions, recurrence and concentration"),
         F.slicer("c4f21cce0000000000s4", 1080, 8, 194, 56, 5000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=WEEK),
         navigator(vid("rknav", 1)),
         note(vid("rkban", 1), X0, 116, 832, 44, 1100,
              "These are OPERATIONAL KPI EXCEPTIONS (At Risk / Critical assessments). They are not formally assessed enterprise risks - no risk-assessment "
              "process (likelihood x consequence) feeds this model.", size=9, color=INK),
         provenance(vid("rkprv", 1), 848, 116, 420),
         F.section(vid("rklbl", 1), X0, 166, W, 1200, "A", "Risk situation", "How large is the critical exposure, and how much of it is recurring?")]
    card_row(V, 188, 76, [
        ("c4f21cce0000000000c1", "Week Critical Assessments", "Critical assessments", None, {}),
        ("c4f21cce0000000000c2", "Week Critical Rate", "Critical rate", None, {}),
        ("c4f21cce0000000000c3", "Newly Critical KPIs", "Newly critical", None, {}),
        ("c4f21cce0000000000c4", "Recurring Critical KPIs", "Recurring (2+ wks)", None, {}),
        (vid("rkcrd", 5), "Persistently Critical KPIs (3+ Weeks)", "Persistent (3+ wks)", None, {}),
        (vid("rkcrd", 6), "Resolved Critical KPIs", "Resolved", None, {}),
        ("c4f21cce0000000000c5", "Projects Requiring Attention", "Projects requiring attention", None, {}),
        (vid("rkcrd", 8), "Status Deteriorated Assessments", "Status deteriorated", None, {})], 1300)
    V += [F.section(vid("rklbl", 2), X0, 272, W, 1400, "B", "Trend & recurrence intelligence",
                    "Is exposure growing, and is the change real or caused by data availability?"),
          line(vid("rktrd", 1), X0, 294, 620, 230, 1500, "Critical-rate and achievement trend",
               [("Weekly Critical Rate Trend", "Critical rate", RED), ("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY)])]
    for i, (m_, lb) in enumerate([("Critical Without Prior Rating", "Critical with no prior rating (new data)"), ("Status Improved Assessments", "Status improved"),
                                  ("Projects Deteriorating", "Projects deteriorating (like-for-like)"), ("Projects Improving", "Projects improving (like-for-like)")]):
        V.append(F.card(vid("rkmov", i), 640 + (i % 2) * 316, 294 + (i // 2) * 117, 312, 113, 1600 + i * 10, m_, lb, value_size=22, label_size=9))
    V.append(F.section(vid("rklbl", 3), X0, 532, W, 1700, "C", "Exception concentration",
                       "Which contractors, departments, areas and projects carry the exception portfolio?"))
    bw = (W - 3 * 8) / 4
    for i, (vid_, cat, m_, dn, hx, t) in enumerate([
            (vid("rkcon", 1), cref("DimProject", "Contractor_Name"), "Week KPI Exception Count", "Exceptions", AMBER, "By contractor (at risk + critical)"),
            (vid("rkcon", 2), cref("DimProject", "Department"), "Week KPI Exception Count", "Exceptions", AMBER, "By department"),
            ("c4f21cce0000000000b1", cref("DimOperationArea", "Operating_Area"), "Share of Critical Exposure", "Share of critical", RED, "By area - share of critical"),
            ("c4f21cce0000000000b2", cref("DimProject", "Project_Name"), "Week Critical Assessments", "Critical", RED, "By project - critical (ranked)")]):
        V.append(bar(vid_, round(X0 + i * (bw + 8), 1), 554, round(bw, 1), 250, 1800 + i * 10, t, cat, [(m_, dn, hx)]))
    V += [F.section(vid("rklbl", 4), X0, 812, W, 1900, "D", "Management attention queue",
                    "Which critical exceptions should be escalated first?  Right-click > Drill through > Project & Contractor Performance"),
          tbl("c4f21cce0000000000p1", X0, 834, W, 320, 2000, "Critical project x KPI exceptions - longest streak first (selected week)",
              [(cref("DimProject", "Contract_No"), "Contract No."), (cref("DimProject", "Project_Name"), "Project"),
               (cref("DimProject", "Contractor_Name"), "Contractor"), (cref("DimProject", "Operating_Area"), "Area"),
               (cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"),
               (mref("Exception Recurrence Class"), "Recurrence"), (mref("Critical Streak (Weeks)"), "Critical streak (wks)"),
               (mref("Current Week Achievement"), "Achievement")],
              sort=(mref("Critical Streak (Weeks)"), "Descending"), filters=[F.measure_filter("x23rkf0000000000d001", "Week Critical Assessments")],
              colors={"Measure.Exception Recurrence Class": "Exception Recurrence Color"}),
          F.section(vid("rklbl", 5), X0, 1162, W, 2100, "E", "Indicators & follow-up", "Which indicators drive exceptions, and what actions are recorded?"),
          tbl("c4f21cce0000000000k1", X0, 1184, 500, 240, 2200, "Indicators driving critical exposure",
              [(cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (mref("Week Critical Assessments"), "Critical"),
               (mref("Share of Critical Exposure"), "Share"), (mref("Recurring Critical KPIs"), "Recurring")],
              sort=(mref("Week Critical Assessments"), "Descending"), filters=[F.measure_filter("x23rkf0000000000e001", "Week KPI Exception Count")], font=8),
          tbl("c4f21cce0000000000d1", 520, 1184, 748, 240, 2300,
              "Deficiencies & corrective actions (Closure status = consultant source text)",
              [(cref("FactKPI", "Project_Name"), "Project"), (cref("FactKPI", "KPI_Code"), "KPI"), (cref("FactKPI", "Deficiency"), "Deficiency"),
               (cref("FactKPI", "Corrective_Action"), "Corrective action"), (cref("FactKPI", "Action_Owner"), "Owner"),
               (cref("FactKPI", "Due Date Display"), "Due"), (cref("FactKPI", "Closure_Status"), "Closure status")],
              filters=load_visual(RSK, "c4f21cce0000000000d1").get("filterConfig", {}).get("filters"), font=8)]
    keep = {v["name"] for v in V} | set(keep_as_is); removed = prune(RSK, keep)
    for v in V: write_visual(RSK, v)
    pj = F.load(os.path.join(PAGES, RSK, "page.json")); pj["displayOption"] = "FitToWidth"; pj["height"] = 1440; pj["visualInteractions"] = []
    save_page(RSK, pj)
    return len(V) + len(keep_as_is), removed

# ================================================================ 5. KPI GOVERNANCE & READINESS (former hidden scratch 'Page 1', same page id)
def kpi_governance():
    scatter = load_visual(KGV, "2f988fcdc5f3475f4fec")
    scatter["position"].update({"x": X0, "y": 624, "width": 620, "height": 300, "z": 1900, "tabOrder": 1900})
    scatter["visual"]["visualContainerObjects"] = F.container_chrome(
        "Performance map - rated KPIs only: achievement (x) vs weekly change (y); not-rated KPIs have no point")
    V = [header(vid("kghdr", 1), "KPI Governance & Readiness",
                "Performance  |  Data readiness  |  Governance readiness - three separate concepts, never merged into one score"),
         F.slicer("70f1203a4a98645a87a0", 900, 8, 206, 56, 3000, cref("DimKPI", "KPI_Domain"), "KPI group (domain)", single=False),
         F.slicer("6b2569913c1c6f974736", 1110, 8, 164, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=WEEK),
         navigator(vid("kgnav", 1)),
         note(vid("kgban", 1), X0, 116, W, 44, 1100,
              "MANDATORY KPI FRAMEWORK - NOT LOADED: the 34-KPI mandatory set (11 lagging / 23 leading; readiness 11 Data Ready / 4 Logic Update / 4 Design-Alignment / "
              "15 Source Required) is not in this model because its source was not supplied. This page governs the OPERATIONAL KPI catalogue (DimKPI); every count "
              "below is computed from the model, none is assumed.", size=9, color=AMBER_DK, bold=False),
         F.section(vid("kglbl", 1), X0, 166, W, 1200, "A", "Governance readiness", "Which KPIs are approved for performance rating, and what is pending?")]
    card_row(V, 188, 76, [
        (vid("kgcrd", 1), "KPIs in Catalogue", "KPIs in catalogue", None, {}),
        (vid("kgcrd", 2), "KPIs Governed for Rating", "Governed for rating", None, {}),
        (vid("kgcrd", 3), "KPIs Not Rated (Governance)", "Not rated - pending", None, {"value_color": MUTED}),
        (vid("kgcrd", 4), "KPIs Not in Governance Log", "Not in governance log", None, {"value_color": MUTED}),
        (vid("kgcrd", 5), "KPIs Without Approved Direction", "Direction not approved", None, {"value_color": MUTED}),
        (vid("kgcrd", 6), "KPIs Without Default Target", "No default target", None, {"value_color": MUTED}),
        (vid("kgcrd", 7), "KPIs Without Data Owner", "No data owner", None, {"value_color": MUTED})], 1300)
    V += [F.section(vid("kglbl", 2), X0, 272, W, 1400, "B", "Data readiness", "Is each KPI measurable from an available source this week?"),
          bar(vid("kgrdy", 1), X0, 294, 410, 300, 1500, "KPIs by readiness status (KPI Master)", cref("DimKPI", "Readiness_Status"),
              [("KPIs in Catalogue", "KPIs", NAVY)]),
          bar(vid("kgnat", 1), 430, 294, 410, 300, 1510, "Leading / lagging: catalogue vs governed", cref("DimKPI", "Indicator_Nature"),
              [("KPIs in Catalogue", "In catalogue", GREY), ("KPIs Governed for Rating", "Governed for rating", NAVY)])]
    for i, (m_, lb) in enumerate([("KPIs Reported This Week", "KPIs with values this week"), ("KPI Reporting Coverage %", "KPI reporting coverage"),
                                  ("Average Data Readiness Score", "Average data-readiness score (KPI Master scale)"), ("KPI Value Completion %", "Value completion (exported rows)")]):
        V.append(F.card(vid("kgdat", i), 848 + (i % 2) * 212, 294 + (i // 2) * 152, 208, 148, 1600 + i * 10, m_, lb, value_size=22, label_size=9))
    V += [F.section(vid("kglbl", 3), X0, 602, W, 1700, "C", "Performance (governed KPIs only)",
                    "How do rated KPIs perform? Values for KPIs pending governance are suppressed, not estimated."),
          scatter,
          bar(vid("kgdom", 1), 640, 624, 628, 300, 1910, "KPI groups: catalogue vs governed for rating", cref("DimKPI", "KPI_Domain"),
              [("KPIs in Catalogue", "In catalogue", GREY), ("KPIs Governed for Rating", "Governed for rating", NAVY)]),
          F.section(vid("kglbl", 4), X0, 932, W, 2000, "D", "KPI governance register",
                    "Per KPI: governance state, data state and (only when governed) performance - kept in separate columns"),
          tbl(vid("kgreg", 1), X0, 954, W, 330, 2100, "Operational KPI catalogue - selected week",
              [(cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (cref("DimKPI", "KPI_Domain"), "Group"),
               (cref("DimKPI", "Indicator_Nature"), "Nature"), (cref("DimKPI", "Readiness_Status"), "Readiness (KPI Master)"),
               (cref("DimKPI", "Data_Owner"), "Data owner"), (mref("KPI Governance State"), "Governance state"),
               (mref("KPI Data State (Week)"), "Data state (week)"), (mref("Governed KPI Achievement"), "Achievement (governed only)")],
              sort=(cref("DimKPI", "KPI_Code"), "Ascending"), colors={"Measure.KPI Governance State": "KPI Governance State Color"}, font=8)]
    keep = {v["name"] for v in V}; removed = prune(KGV, keep)
    for v in V: write_visual(KGV, v)
    pj = F.load(os.path.join(PAGES, KGV, "page.json"))
    pj["displayName"] = "KPI Governance & Readiness"; pj.pop("visibility", None)
    pj["displayOption"] = "FitToWidth"; pj["height"] = 1296
    save_page(KGV, pj)
    return len(V), removed

# ================================================================ 6. MODEL ASSURANCE -> Governance & Model Assurance Control Room (stays hidden)
def model_assurance():
    def place(vid_, x, y, w, h, z):
        v = load_visual(MAP, vid_); v["position"].update({"x": x, "y": y, "width": w, "height": h, "z": z, "tabOrder": z}); return v
    V = [header("b3e7f1a2000000000h01", "Governance & Model Assurance Control Room",
                "Data quality, source availability and model integrity - NOT operational HSSE performance  (author page, hidden in reading view)"),
         week_slicer(vid("maswk", 1), 1110, 164), navigator(vid("manav", 1)),
         F.section("cpi23ma000000000l001", X0, 116, W, 1100, "1", "Source availability", "Are all required sources present with the expected schema?"),
         place("cpi23ma000000000c001", X0, 138, 202, 230, 1200), place("cpi23ma000000000t001", 222, 138, 1046, 230, 1210),
         F.section(vid("malbl", 2), X0, 376, W, 1300, "2", "Data completeness & reporting coverage", "How complete is the evidence behind the selected week?")]
    card_row(V, 398, 84, [
        (vid("macmp", 1), "KPI Value Completion %", "KPI value completion (exported rows)", None, {}),
        (vid("macmp", 2), "Rated Coverage %", "Rated coverage", None, {}),
        (vid("macmp", 3), "Reporting Coverage %", "Projects reporting", None, {}),
        (vid("macmp", 4), "Not Rated Share", "Not rated share", None, {"value_color": MUTED}),
        (vid("macmp", 5), "Unassessed Share", "No-assessment share", None, {"value_color": MUTED}),
        (vid("macmp", 6), "KPI Reporting Coverage %", "KPI reporting coverage", None, {})], 1400)
    V.append(F.section(vid("malbl", 3), X0, 490, W, 1500, "3", "Entity & semantic-model integrity",
                       "Do keys, identities and inventory counts reconcile? (baseline: 20 consultants / 99 projects / 12 contractors; conflicts = 0)"))
    ent = [f"cpi22ma000000000c{i:03d}" for i in range(12)] + [f"b3e7f1a2000000000n0{i}" for i in range(1, 7)]
    for i, v_ in enumerate(ent):
        V.append(place(v_, X0 + (i % 6) * 210, 512 + (i // 6) * 88, 206, 84, 1600 + i * 10))
    y4 = 512 + 3 * 88 + 8
    V.append(F.section("b3e7f1a2000000000t0a", X0, y4, W, 1800, "4", "Calculation QA gates",
                       "Do governed calculations reconcile with the source and baseline? (expected 0 unless noted)"))
    gates = [f"b3e7f1a2000000000g0{i}" for i in range(1, 10)]
    for i, v_ in enumerate(gates):
        V.append(place(v_, X0 + (i % 5) * 252, y4 + 22 + (i // 5) * 92, 248, 88, 1900 + i * 10))
    V.append(place("b3e7f1a2000000000t0s", X0 + 4 * 252, y4 + 22 + 92, 248, 88, 2000))
    y5 = y4 + 22 + 2 * 92 + 8
    V.append(F.section("b3e7f1a2000000000t0b", X0, y5, W, 2100, "5", "Governance decisions pending",
                       "What must be approved before results can be treated as official?"))
    card_row(V, y5 + 22, 84, [
        (vid("magov", 1), "KPIs Governed for Rating", "KPIs governed for rating", None, {}),
        (vid("magov", 2), "KPIs Not Rated (Governance)", "KPIs not rated - pending", None, {"value_color": MUTED}),
        (vid("magov", 3), "KPIs Without Approved Direction", "Direction not approved", None, {"value_color": MUTED}),
        (vid("magov", 4), "KPIs Without Default Target", "No default target", None, {"value_color": MUTED})], 2200, width=620)
    V.append(note(vid("magov", 9), 640, y5 + 22, 628, 84, 2300,
                  "Pending decisions: (1) achievement cap above 100% for higher-is-better KPIs; (2) KPI-weighted vs project-weighted portfolio aggregation; "
                  "(3) Projects Requiring Attention thresholds (DEMO 60% / 85%); (4) Consultant Accountability Framework; (5) Mandatory KPI framework source; "
                  "(6) submission cut-off and evidence register.", size=9, color=INK))
    y6 = y5 + 22 + 84 + 8
    V.append(F.section(vid("malbl", 6), X0, y6, W, 2400, "6", "Reporting limitations", "What must readers know before using these results?"))
    V.append(place("b3e7f1a2000000000t0c", X0, y6 + 22, W, 280, 2500))
    keep = {v["name"] for v in V}; removed = prune(MAP, keep)
    for v in V: write_visual(MAP, v)
    pj = F.load(os.path.join(PAGES, MAP, "page.json")); pj["displayOption"] = "FitToWidth"; pj["height"] = y6 + 22 + 280 + 12
    assert pj.get("visibility") == "HiddenInViewMode"
    save_page(MAP, pj)
    return len(V), removed

if __name__ == "__main__":
    res = {"Executive Overview": executive(), "Operation Area Performance": regional(), "Project & Contractor Performance": project(),
           "Risk & Exceptions": risk(), "KPI Governance & Readiness (was Page 1)": kpi_governance(), "Model Assurance": model_assurance()}
    pp = os.path.join(PAGES, "pages.json"); po = F.load(pp)
    po["activePageName"] = EXO                      # open on the Executive Command Center
    F.save(pp, po)
    for k, (n, rem) in res.items(): print(f"{k:<45} visuals={n:<3} removed={rem}")
