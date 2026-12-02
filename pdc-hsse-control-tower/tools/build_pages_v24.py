"""V2.4 Executive Design Perfection - page builder for every page EXCEPT the frozen Consultant page.

Layout follows DESIGN_SYSTEM.json (measured from the approved Consultant page):
  header 0-72 | banner row y=76 h=46 (note 12..632, provenance 636..1268) | first section label y=126
  section label h=22, content directly below, 8 px between blocks | card gap 4, panel gap 8 | margins 12 / 1268.
Text rule: card values are single-line, so long dynamic text lives in wrapping tables/textboxes or in cards sized for the
worst case (tools/qa/visual_audit.py). No page navigator (its buttons truncate long page names).
    python3 tools/build_pages_v24.py
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cpi_page as F          # factories only
import build_exec_pages as E        # helpers + guard; its __main__ is NOT run
from design_system import TOKENS as T

PAGES, FROZEN = F.PAGES, E.FROZEN
EXO, OAP, PRJ, RSK, MAP, KGV = E.EXO, E.OAP, E.PRJ, E.RSK, E.MAP, E.KGV
NAVY, MUTED, INK, AMBER_DK = F.NAVY, F.MUTED, F.INK, F.AMBER_DK
GREEN, AMBER, RED, GREY, LGREY = E.GREEN, E.AMBER, E.RED, E.GREY, E.LGREY
X0, W, R = T["grid"]["content_left"], T["grid"]["content_width"], T["grid"]["content_right"]
CG, PG, SG = T["grid"]["card_gap"], T["grid"]["panel_gap"], T["grid"]["section_gap"]
LBL = T["section_label"]["height"]
PRIMARY_H, CONTEXT_H = T["card_families"]["primary"]["height"], T["card_families"]["context"]["height"]
RELEASE = "Release V2.4"
mref, cref = F.mref, F.cref
vid = E.vid

def header(name, title, subtitle):
    return E.header(name, title, f"{subtitle}  |  {RELEASE}")

def banner(V, code, note_text):
    """Standard banner row (identical geometry to the approved page): wrapping note + provenance card (9 pt fits worst case)."""
    b = T["banner_row"]
    V.append(E.note(vid(code + "bn", 1), b["note"]["x"], b["y"], b["note"]["width"], b["height"], 1100, note_text, size=9, color=INK))
    V.append(F.card(vid(code + "pv", 1), b["provenance_card"]["x"], b["y"], b["provenance_card"]["width"], b["height"], 1110,
                    "Data Provenance Status", "Data provenance", value_size=9, value_color=AMBER_DK, label_size=8))

class Cursor:
    """Vertical rhythm: section label, content directly under it, SG px to the next block."""
    def __init__(self, V, code, y=T["first_section_y"]):
        self.V, self.code, self.y, self.n, self.z = V, code, y, 0, 1200
    def section(self, letter, title, question):
        self.n += 1; self.z += 100
        self.V.append(F.section(vid(self.code + "lb", self.n), X0, self.y, W, self.z, letter, title, question))
        self.y += LBL
        return self.y
    def advance(self, h): self.y += h + SG
    def gap(self, h): self.y += h + CG

def equal_row(V, y, h, specs, z0, x0=X0, width=W):
    """Cards of one family: identical width/height, 4 px gaps (widths rounded to 0.1 px)."""
    n = len(specs); wd = round((width - CG * (n - 1)) / n, 1)
    for i, (name, measure, label, kw) in enumerate(specs):
        V.append(F.card(name, round(x0 + i * (wd + CG), 1), y, wd, h, z0 + i * 10, measure, label, **kw))
    return wd

def grid_cards(V, x0, y, width, height, cols, rows, specs, z0, **kw):
    wd = round((width - CG * (cols - 1)) / cols, 1); hh = round((height - CG * (rows - 1)) / rows, 1)
    for i, (name, measure, label) in enumerate(specs):
        V.append(F.card(name, round(x0 + (i % cols) * (wd + CG), 1), round(y + (i // cols) * (hh + CG), 1), wd, hh, z0 + i * 10, measure, label, **kw))

def finish(page, V, height, keep_as_is=(), interactions=None, extra=None):
    keep = {v["name"] for v in V} | set(keep_as_is)
    removed = E.prune(page, keep)
    for v in V: E.write_visual(page, v)
    pj = F.load(os.path.join(PAGES, page, "page.json"))
    pj["displayOption"] = T["canvas"]["displayOption"]; pj["height"] = int(height)
    if interactions is not None: pj["visualInteractions"] = interactions
    if extra: extra(pj)
    E.save_page(page, pj)
    return len(keep), removed

def reposition_header_slicer(page, name, x, w):
    v = E.load_visual(page, name)
    v["position"].update({"x": x, "y": T["header"]["slicer_y"], "width": w, "height": T["header"]["slicer_height"]})
    return v

# ================================================================ Executive Overview - Executive Command Center
def executive():
    V = [header("f573837c974492b12565", "Executive Command Center",
                "HSSE portfolio performance, direction, regional drivers, exposure and decisions - selected week"),
         F.slicer("5fba03cd4c71911b4e36", 946, 8, 160, 56, 3000, cref("DimOperationArea", "Operating_Area"), "Operation Area", single=False),
         E.week_slicer("8af12ebd41d80228c716", 1110, 164)]
    banner(V, "ex", "Portfolio view of HSSE KPI performance for the selected week. Rates use rated assessments only; missing or "
                    "not-rated data is shown as a data state, never as failure.")
    c = Cursor(V, "ex")
    y = c.section("A", "Executive signal", "What is the current HSSE performance, and is it improving?")
    V.append(F.card(vid("exhd", 1), X0, y, W, 46, 1300, "Portfolio Status Headline", "Executive signal (selected week)",
                    value_size=10, value_color=NAVY, label_size=8))
    c.gap(46)
    tiles = [("ef0aa266aaac2ab0baa3", "Current Week Achievement", "Achievement (KPI-weighted)", "Ctx Achievement", "Compared with"),
             ("f4a5b6c7d8e9f0a1b2dd", "Like-for-Like Achievement Change (pp)", "Weekly change, like-for-like (pp)", "Ctx Change", "Comparability"),
             ("2af2721ea869ffebdfc3", "YTD Average Achievement", "Year-to-date achievement", "Ctx YTD", "Period"),
             ("ab1aa4cc99330882c8ce", "Week On Target Rate", "On target rate", "Ctx On Target", "Basis"),
             ("9d56cd1650182a3ca097", "Week Critical Rate", "Critical rate", "Ctx Critical", "Movement"),
             ("b6c7d8e9f0a1b2c3d4ff", "Week KPI Exception Rate", "Exception rate (at risk + critical)", "Ctx Exceptions", "Count"),
             ("d8e9f0a1b2c3d4e5f6bb", "Projects Requiring Attention", "Projects requiring attention", "Ctx Attention", "Scope"),
             ("dbdb78b40920e57a3c60", "Rated Coverage %", "Rated coverage", "Ctx Coverage", "Evidence base")]
    ctx_h = T["card_families"]["context_line"]["height"]
    for r in range(2):
        row = tiles[r * 4:(r + 1) * 4]; wd = round((W - 3 * CG) / 4, 1)
        for i, (vid_, m, lb, cm, cl) in enumerate(row):
            x = round(X0 + i * (wd + CG), 1)
            kw = {"color_measure": "Performance Trend Color"} if "Like-for-Like" in m else {}
            V.append(F.card(vid_, x, c.y, wd, PRIMARY_H, 1400 + r * 100 + i * 10, m, lb, **kw))
            V.append(F.card(vid("exc" + str(r), i), x, c.y + PRIMARY_H + CG, wd, ctx_h, 1405 + r * 100 + i * 10, cm, cl,
                            value_size=9, value_color=MUTED, label_size=7))
        c.gap(PRIMARY_H + CG + ctx_h) if r == 0 else c.advance(PRIMARY_H + CG + ctx_h)
    y = c.section("B", "Portfolio health", "How is performance distributed, where is it heading, and how complete is the evidence?")
    H = 248
    V += [E.stacked100(vid("exst", 1), X0, y, 500, H, 1700, "Assessment status mix by Operation Area (100%, selected week)",
                       cref("DimOperationArea", "Operating_Area"),
                       [("Week On Target Assessments", "On target", GREEN), ("Week At Risk Assessments", "At risk", AMBER),
                        ("Week Critical Assessments", "Critical", RED), ("Week Not Rated Assessments", "Not rated (governance)", GREY),
                        ("Week Unassessed Assessments", "No assessment (missing data)", LGREY)]),
          E.line("bad4763dce1746a1b25d", X0 + 500 + PG, y, 480, H, 1710, "Portfolio trend up to the selected week",
                 [("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY), ("Weekly Critical Rate Trend", "Critical rate", RED)])]
    gx = X0 + 500 + PG + 480 + PG
    grid_cards(V, gx, y, R - gx, H, 1, 4, [(vid("exev", 0), "Reporting Coverage %", "Projects reporting (of assigned)"),
                                            (vid("exev", 1), "Not Rated Share", "Not-rated share (governance)"),
                                            (vid("exev", 2), "Unassessed Share", "No-assessment share (missing data)"),
                                            (vid("exev", 3), "Required Sources Not OK", "Required sources not OK")], 1720,
               value_size=16, label_size=8)
    c.advance(H)
    y = c.section("C", "Operation Area intelligence", "Which areas drive the result, and where is critical exposure concentrated?")
    V += [F.table("e0a2b3c4d5e6f7a80004", X0, y, 828, 230, 1800, "Area scorecard - normalised rates (areas differ in project count)",
                  [(cref("DimOperationArea", "Operating_Area"), "Area"), (mref("Assigned Projects"), "Projects"),
                   (mref("Portfolio Achievement (Project-Weighted)"), "Achievement (project-weighted)"), (mref("Week On Target Rate"), "On target"),
                   (mref("Week Critical Rate"), "Critical"), (mref("Week KPI Exception Rate"), "Exception rate"),
                   (mref("Attention Share of Projects"), "Projects needing attention"), (mref("Reporting Coverage %"), "Reporting coverage"),
                   (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"), (mref("Performance Trend"), "Trend")],
                  sort=(cref("DimOperationArea", "Operating_Area"), "Ascending"), filters=E.WKR("x23exf0000000000c001"),
                  colors={"Measure.Performance Trend": "Performance Trend Color"}),
          E.bar("e0a2b3c4d5e6f7a80002", X0 + 828 + PG, y, R - (X0 + 828 + PG), 230, 1810, "Share of critical exposure by area (selected week)",
                cref("DimOperationArea", "Operating_Area"), [("Share of Critical Exposure", "Share of critical assessments", RED)])]
    c.advance(230)
    y = c.section("D", "Executive attention", "Which projects need attention now?  Right-click a project > Drill through > Project & Contractor Performance")
    H = 296
    V.append(F.table("e0a2b3c4d5e6f7a80003", X0, y, 880, H, 1900, "Priority projects - sorted by critical rate (selected week)",
                     [(cref("DimProject", "Contract_No"), "Contract No."), (cref("DimProject", "Project_Name"), "Project"),
                      (cref("DimProject", "Operating_Area"), "Area"), (cref("DimProject", "Contractor_Name"), "Contractor"),
                      (mref("Attention Status"), "Attention"), (mref("Current Week Achievement"), "Achievement"),
                      (mref("Week Critical Rate"), "Critical rate"), (mref("Recurring Critical KPIs"), "Recurring critical"),
                      (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"), (mref("Performance Trend"), "Trend")],
                     sort=(mref("Week Critical Rate"), "Descending"), filters=E.WKR("x23exf0000000000d001"),
                     colors={"Measure.Attention Status": "Attention Status Color", "Measure.Performance Trend": "Performance Trend Color"}))
    gx = X0 + 880 + PG
    grid_cards(V, gx, y, R - gx, H, 2, 3, [(vid("exrc", 0), "Newly Critical KPIs", "Newly critical KPIs"),
                                           (vid("exrc", 1), "Recurring Critical KPIs", "Recurring critical (2+ weeks)"),
                                           (vid("exrc", 2), "Persistently Critical KPIs (3+ Weeks)", "Persistent critical (3+ weeks)"),
                                           (vid("exrc", 3), "Resolved Critical KPIs", "Resolved critical"),
                                           (vid("exrc", 4), "Status Deteriorated Assessments", "Status deteriorated"),
                                           (vid("exrc", 5), "Projects Deteriorating", "Projects deteriorating")], 1910, value_size=20, label_size=9)
    c.advance(H)
    y = c.section("E", "Decision support", "What should management review this week?")
    V.append(F.table(vid("exfp", 1), X0, y, W, 170, 2000,
                     "Analytical recommendations - derived from measured facts; NOT recorded management decisions",
                     [(cref("ExecFocusPrompt", "Prompt_Topic"), "Topic"), (mref("Focus Prompt"), "Recommendation (wraps)")],
                     sort=(cref("ExecFocusPrompt", "Prompt_Topic"), "Ascending"), font=9))
    c.gap(170)
    V.append(E.note(vid("exnt", 1), X0, c.y, W, 40, 2100,
                    "Like-for-like change compares only KPIs rated in both weeks. The attention rule and portfolio aggregation are PROVISIONAL "
                    "(governance decisions pending). Achievement is not capped above 100%."))
    c.y += 40
    return finish(EXO, V, c.y + 12, interactions=[])

# ================================================================ Operation Area - Regional Intelligence
def regional():
    AREA = cref("DimOperationArea", "Operating_Area")
    s1 = E.load_visual(OAP, "a0c1e2000000000000s1")      # keeps the intentional COA focus preset
    s1["position"].update({"x": 946, "y": 8, "width": 160, "height": 56})
    s1["visual"]["objects"]["header"] = [{"properties": {"text": F.s("Focus area"), "bold": F.b(True)}}]
    V = [header("a0c1e2000000000000h1", "Regional Performance Intelligence", "COA, EOA, SOA, WOA - normalised comparison, trends and risk concentration"),
         s1, E.week_slicer("a0c1e2000000000000s2", 1110, 164)]
    banner(V, "oa", "Sections A-C compare all four areas and ignore the Focus-area slicer. Sections D-E analyse the focus area "
                    "(default COA, an intentional preset).")
    c = Cursor(V, "oa")
    y = c.section("A", "Regional performance profile", "How does each area perform on a like-for-like basis?")
    V.append(F.table(vid("oasc", 1), X0, y, W, 170, 1300, "Area scorecard (selected week)",
                     [(AREA, "Area"), (mref("Assigned Projects"), "Active projects"), (mref("Reporting Coverage %"), "Reporting coverage"),
                      (mref("Portfolio Achievement (Project-Weighted)"), "Achievement (project-weighted)"), (mref("Current Week Achievement"), "Achievement (KPI-weighted)"),
                      (mref("Week On Target Rate"), "On target"), (mref("Week Critical Rate"), "Critical"), (mref("Week KPI Exception Rate"), "Exception rate"),
                      (mref("Attention Share of Projects"), "Projects needing attention"), (mref("Like-for-Like Achievement Change (pp)"), "Weekly change (pp)"),
                      (mref("Performance Trend"), "Trend")],
                     sort=(AREA, "Ascending"), filters=E.WKR("x23oaf0000000000a001"), colors={"Measure.Performance Trend": "Performance Trend Color"}))
    c.advance(170)
    y = c.section("B", "Regional comparison", "Which area leads or lags on each normalised dimension?")
    bw = round((W - 3 * PG) / 4, 1)
    for i, (vid_, m, dn, hx, t) in enumerate([(vid("oabr", 1), "Portfolio Achievement (Project-Weighted)", "Achievement", NAVY, "Achievement (project-weighted, provisional)"),
                                              ("a0c1e2000000000000b1", "Week On Target Rate", "On target", GREEN, "On target rate"),
                                              (vid("oabr", 3), "Week Critical Rate", "Critical", RED, "Critical rate"),
                                              ("a0c1e2000000000000b2", "Week KPI Exception Rate", "Exceptions", AMBER, "Exception rate (at risk + critical)")]):
        V.append(E.bar(vid_, round(X0 + i * (bw + PG), 1), y, bw, 210, 1400 + i * 10, t, AREA, [(m, dn, hx)]))
    c.advance(210)
    y = c.section("C", "Regional trends", "Which areas are improving or deteriorating over time?")
    hw = round((W - PG) / 2, 1)
    V += [E.line("a0c1e2000000000000t1", X0, y, hw, 240, 1500, "Achievement trend by area (KPI-weighted)", [("Weekly Achievement Trend", "Achievement", NAVY)], by=AREA),
          E.line(vid("oatr", 2), X0 + hw + PG, y, hw, 240, 1510, "Critical-rate trend by area", [("Weekly Critical Rate Trend", "Critical rate", RED)], by=AREA)]
    c.advance(240)
    y = c.section("D", "Risk concentration - focus area", "Which departments, KPI groups and projects drive under-performance in the focus area?")
    tw = round((W - 2 * PG) / 3, 1)
    V += [F.table(vid("oadp", 1), X0, y, tw, 250, 1600, "Departments",
                  [(cref("DimProject", "Department"), "Department"), (mref("Assigned Projects"), "Projects"), (mref("Current Week Achievement"), "Achievement"),
                   (mref("Week Critical Rate"), "Critical"), (mref("Share of Critical Exposure"), "Share of critical")],
                  sort=(mref("Share of Critical Exposure"), "Descending"), filters=E.WKR("x23oaf0000000000d001")),
          E.bar(vid("oadm", 1), round(X0 + tw + PG, 1), y, tw, 250, 1610, "KPI groups (domains) - exceptions", cref("DimKPI", "KPI_Domain"),
                [("Week Critical Assessments", "Critical", RED), ("Week At Risk Assessments", "At risk", AMBER)]),
          F.table("a0c1e2000000000000p1", round(X0 + 2 * (tw + PG), 1), y, tw, 250, 1620, "Projects (drill through to project detail)",
                  [(cref("DimProject", "Contract_No"), "Contract"), (cref("DimProject", "Project_Name"), "Project"),
                   (mref("Week Critical Rate"), "Critical"), (mref("Attention Status"), "Attention")],
                  sort=(mref("Week Critical Rate"), "Descending"), filters=E.WKR("x23oaf0000000000d002"), colors={"Measure.Attention Status": "Attention Status Color"})]
    c.advance(250)
    y = c.section("E", "Regional drill-down", "Expand Area > Department > Project > KPI with the +/- buttons")
    V.append(E.matrix(vid("oamx", 1), X0, y, W, 300, 1700, "Operation Area > Department > Project > KPI (selected week)",
                      [(AREA, "Area"), (cref("DimProject", "Department"), "Department"), (cref("DimProject", "Project_Name"), "Project"),
                       (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI")],
                      [("Current Week Achievement", "Achievement"), ("Week Critical Rate", "Critical rate"),
                       ("Week KPI Exception Count", "Exceptions"), ("Week Critical Assessments", "Critical")]))
    c.y += 300
    cmp = [vid("oasc", 1), vid("oabr", 1), "a0c1e2000000000000b1", vid("oabr", 3), "a0c1e2000000000000b2", "a0c1e2000000000000t1", vid("oatr", 2)]
    return finish(OAP, V, c.y + 12, interactions=[{"source": "a0c1e2000000000000s1", "target": t, "type": "NoFilter"} for t in cmp])

# ================================================================ Project & Contractor - Project Intelligence
def project():
    keep_as_is = ["cpi22dt0000000000k01"]                                   # Back button (unchanged)
    V = [header("f1b2c3d4e5f6a7b80001", "Project Performance Intelligence", "Drill-through on Contract No. - profile, health, diagnostics, recurrence, follow-up"),
         reposition_header_slicer(PRJ, "f1b2c3d4e5f6a7b80002", 626, 200),     # area (no preset)
         reposition_header_slicer(PRJ, "f1b2c3d4e5f6a7b80003", 830, 246),     # project
         F.slicer("f1b2c3d4e5f6a7b80004", 1080, 8, 194, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=E.WEEK)]
    b = T["banner_row"]
    V += [F.card(vid("prfc", 1), X0, b["y"], b["note"]["width"], b["height"], 1100, "Project Display", "Project in focus", value_size=11, value_color=NAVY, label_size=8),
          F.card(vid("prpv", 1), b["provenance_card"]["x"], b["y"], b["provenance_card"]["width"], b["height"], 1110,
                 "Data Provenance Status", "Data provenance", value_size=9, value_color=AMBER_DK, label_size=8)]
    c = Cursor(V, "pr")
    y = c.section("A", "Project profile", "Who is responsible, and where does the project sit?")
    t11 = {"value_size": 11, "value_color": INK}
    equal_row(V, y, CONTEXT_H, [(vid("prp1", 1), "Project Contract Display", "Contract No.", t11),
                                (vid("prp1", 2), "Project Area Display", "Operation Area", t11),
                                (vid("prp1", 3), "Project Department Display", "Department", t11)], 1300)
    c.gap(CONTEXT_H)
    equal_row(V, c.y, CONTEXT_H, [(vid("prp2", 1), "Project Contractor Display", "Contractor (company)", t11),
                                  (vid("prp2", 2), "Project Consultant Display", "Consultant (person)", t11),
                                  (vid("prp2", 3), "Portfolio Reporting Status", "Reporting status (project status is not in source)", t11)], 1340)
    c.advance(CONTEXT_H)
    y = c.section("B", "Project health", "How is the project performing this week?")
    equal_row(V, y, PRIMARY_H, [("f1b2c3d4e5f6a7b80021", "Current Week Achievement", "Achievement (KPI-weighted)", {}),
                                ("f1b2c3d4e5f6a7b80022", "Week On Target Assessments", "On target assessments", {}),
                                ("f1b2c3d4e5f6a7b80023", "Week At Risk Assessments", "At risk assessments", {}),
                                ("f1b2c3d4e5f6a7b80024", "Week Critical Assessments", "Critical assessments", {}),
                                (vid("prhl", 5), "Week KPI Exception Rate", "Exception rate", {}),
                                ("f1b2c3d4e5f6a7b80025", "Like-for-Like Achievement Change (pp)", "Weekly change, like-for-like (pp)",
                                 {"color_measure": "Performance Trend Color"})], 1400)
    c.advance(PRIMARY_H)
    y = c.section("C", "KPI diagnostics & recurrence", "Which KPI groups drive the deviation, and is it isolated or recurring?")
    V.append(E.bar(vid("prdm", 1), X0, y, 620, 250, 1500, "Exceptions by KPI group (domain), selected week", cref("DimKPI", "KPI_Domain"),
                   [("Week Critical Assessments", "Critical", RED), ("Week At Risk Assessments", "At risk", AMBER)]))
    gx = X0 + 620 + PG
    grid_cards(V, gx, y, R - gx, 250, 3, 2, [(vid("prrc", 0), "Newly Critical KPIs", "Newly critical"),
                                             (vid("prrc", 1), "Recurring Critical KPIs", "Recurring critical (2+ weeks)"),
                                             (vid("prrc", 2), "Persistently Critical KPIs (3+ Weeks)", "Persistent critical (3+ weeks)"),
                                             (vid("prrc", 3), "Resolved Critical KPIs", "Resolved critical"),
                                             (vid("prrc", 4), "Status Deteriorated Assessments", "Status deteriorated"),
                                             (vid("prrc", 5), "Status Improved Assessments", "Status improved")], 1510, value_size=20, label_size=9)
    c.advance(250)
    y = c.section("D", "Performance history", "What is the trend up to the selected week?")
    V.append(E.line("f1b2c3d4e5f6a7b80030", X0, y, W, 220, 1600, "Achievement and critical-rate trend (project scope)",
                    [("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY), ("Weekly Critical Rate Trend", "Critical rate", RED)]))
    c.advance(220)
    y = c.section("E", "Priority KPI deviations", "Which indicators require follow-up, and for how long have they been critical?")
    V.append(F.table("f1b2c3d4e5f6a7b80040", X0, y, W, 300, 1700, "At-risk and critical KPIs - selected week (recurrence needs one project in focus)",
                     [(cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (cref("DimKPI", "KPI_Domain"), "Group"),
                      (mref("Week KPI Value (Avg)"), "Value"), (mref("Week KPI Target (Avg)"), "Target"), (mref("Current Week Achievement"), "Achievement"),
                      (mref("Week Critical Assessments"), "Critical"), (mref("Week At Risk Assessments"), "At risk"),
                      (mref("Exception Recurrence Class"), "Recurrence"), (mref("Critical Streak (Weeks)"), "Critical streak (weeks)")],
                     sort=(mref("Current Week Achievement"), "Ascending"), filters=[F.measure_filter("x23prf0000000000e001", "Week KPI Exception Count")],
                     colors={"Measure.Exception Recurrence Class": "Exception Recurrence Color"}))
    c.advance(300)
    y = c.section("F", "Follow-up", "Which deficiencies and corrective actions are open?")
    V.append(F.table("f1b2c3d4e5f6a7b80050", X0, y, W, 200, 1800,
                     "Deficiencies & corrective actions - selected week (closure status is consultant source text; lifecycle not governed)",
                     [(cref("FactKPI", "KPI_Code"), "KPI"), (cref("FactKPI", "Deficiency"), "Deficiency"), (cref("FactKPI", "Corrective_Action"), "Corrective action"),
                      (cref("FactKPI", "Action_Owner"), "Owner"), (cref("FactKPI", "Due Date Display"), "Due"), (cref("FactKPI", "Closure_Status"), "Closure status (source)")],
                     filters=E.load_visual(PRJ, "f1b2c3d4e5f6a7b80050").get("filterConfig", {}).get("filters"), font=8))
    c.y += 200
    def keep_dt(pj): assert pj.get("pageBinding", {}).get("type") == "Drillthrough"
    return finish(PRJ, V, c.y + 12, keep_as_is=keep_as_is, interactions=[], extra=keep_dt)

# ================================================================ Risk & Exceptions - escalation view
def risk():
    V = [header("c4f21cce0000000000h1", "Risk & Exception Intelligence", "Management escalation of operational KPI exceptions - recurrence and concentration"),
         reposition_header_slicer(RSK, "c4f21cce0000000000s1", 440, 182), reposition_header_slicer(RSK, "c4f21cce0000000000s2", 626, 200),
         reposition_header_slicer(RSK, "c4f21cce0000000000s3", 830, 246),
         F.slicer("c4f21cce0000000000s4", 1080, 8, 194, 56, 5000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=E.WEEK)]
    banner(V, "rk", "Operational KPI EXCEPTIONS (At Risk / Critical assessments), not formally assessed enterprise risks: "
                    "no likelihood x consequence assessment feeds this model.")
    c = Cursor(V, "rk")
    y = c.section("A", "Risk situation", "How large is the critical exposure, and how much of it is recurring?")
    equal_row(V, y, PRIMARY_H, [("c4f21cce0000000000c1", "Week Critical Assessments", "Critical assessments", {}),
                                ("c4f21cce0000000000c2", "Week Critical Rate", "Critical rate", {}),
                                ("c4f21cce0000000000c3", "Newly Critical KPIs", "Newly critical", {}),
                                ("c4f21cce0000000000c4", "Recurring Critical KPIs", "Recurring (2+ weeks)", {}),
                                (vid("rkcd", 5), "Persistently Critical KPIs (3+ Weeks)", "Persistent (3+ weeks)", {}),
                                (vid("rkcd", 6), "Resolved Critical KPIs", "Resolved", {}),
                                ("c4f21cce0000000000c5", "Projects Requiring Attention", "Projects requiring attention", {}),
                                (vid("rkcd", 8), "Status Deteriorated Assessments", "Status deteriorated", {})], 1300)
    c.advance(PRIMARY_H)
    y = c.section("B", "Trend & recurrence intelligence", "Is exposure growing, and is the change real or caused by data availability?")
    V.append(E.line(vid("rktr", 1), X0, y, 620, 230, 1400, "Critical-rate and achievement trend",
                    [("Weekly Critical Rate Trend", "Critical rate", RED), ("Weekly Achievement Trend", "Achievement (KPI-weighted)", NAVY)]))
    gx = X0 + 620 + PG
    grid_cards(V, gx, y, R - gx, 230, 2, 2, [(vid("rkmv", 0), "Critical Without Prior Rating", "Critical with no prior rating (new data)"),
                                             (vid("rkmv", 1), "Status Improved Assessments", "Status improved"),
                                             (vid("rkmv", 2), "Projects Deteriorating", "Projects deteriorating (like-for-like)"),
                                             (vid("rkmv", 3), "Projects Improving", "Projects improving (like-for-like)")], 1410, value_size=20, label_size=9)
    c.advance(230)
    y = c.section("C", "Exception concentration", "Which contractors, departments, areas and projects carry the exception portfolio?")
    bw = round((W - 3 * PG) / 4, 1)
    for i, (vid_, cat, m, dn, hx, t) in enumerate([
            (vid("rkcn", 1), cref("DimProject", "Contractor_Name"), "Week KPI Exception Count", "Exceptions", AMBER, "By contractor (at risk + critical)"),
            (vid("rkcn", 2), cref("DimProject", "Department"), "Week KPI Exception Count", "Exceptions", AMBER, "By department"),
            ("c4f21cce0000000000b1", cref("DimOperationArea", "Operating_Area"), "Share of Critical Exposure", "Share of critical", RED, "By area - share of critical"),
            ("c4f21cce0000000000b2", cref("DimProject", "Project_Name"), "Week Critical Assessments", "Critical", RED, "By project - critical (ranked)")]):
        V.append(E.bar(vid_, round(X0 + i * (bw + PG), 1), y, bw, 250, 1500 + i * 10, t, cat, [(m, dn, hx)]))
    c.advance(250)
    y = c.section("D", "Management attention queue", "Which critical exceptions should be escalated first?  Right-click > Drill through > Project & Contractor Performance")
    V.append(F.table("c4f21cce0000000000p1", X0, y, W, 320, 1600, "Critical project x KPI exceptions - longest streak first (selected week)",
                     [(cref("DimProject", "Contract_No"), "Contract No."), (cref("DimProject", "Project_Name"), "Project"),
                      (cref("DimProject", "Contractor_Name"), "Contractor"), (cref("DimProject", "Operating_Area"), "Area"),
                      (cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"),
                      (mref("Exception Recurrence Class"), "Recurrence"), (mref("Critical Streak (Weeks)"), "Critical streak (weeks)"),
                      (mref("Current Week Achievement"), "Achievement")],
                     sort=(mref("Critical Streak (Weeks)"), "Descending"), filters=[F.measure_filter("x23rkf0000000000d001", "Week Critical Assessments")],
                     colors={"Measure.Exception Recurrence Class": "Exception Recurrence Color"}))
    c.advance(320)
    y = c.section("E", "Indicators & follow-up", "Which indicators drive exceptions, and what actions are recorded?")
    V += [F.table("c4f21cce0000000000k1", X0, y, 500, 240, 1700, "Indicators driving critical exposure",
                  [(cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (mref("Week Critical Assessments"), "Critical"),
                   (mref("Share of Critical Exposure"), "Share"), (mref("Recurring Critical KPIs"), "Recurring")],
                  sort=(mref("Week Critical Assessments"), "Descending"), filters=[F.measure_filter("x23rkf0000000000e001", "Week KPI Exception Count")], font=8),
          F.table("c4f21cce0000000000d1", X0 + 500 + PG, y, R - (X0 + 500 + PG), 240, 1710, "Deficiencies & corrective actions (closure status = consultant source text)",
                  [(cref("FactKPI", "Project_Name"), "Project"), (cref("FactKPI", "KPI_Code"), "KPI"), (cref("FactKPI", "Deficiency"), "Deficiency"),
                   (cref("FactKPI", "Corrective_Action"), "Corrective action"), (cref("FactKPI", "Action_Owner"), "Owner"),
                   (cref("FactKPI", "Due Date Display"), "Due"), (cref("FactKPI", "Closure_Status"), "Closure status")],
                  filters=E.load_visual(RSK, "c4f21cce0000000000d1").get("filterConfig", {}).get("filters"), font=8)]
    c.y += 240
    return finish(RSK, V, c.y + 12, interactions=[])

# ================================================================ KPI Governance & Readiness
def kpi_governance():
    scatter = E.load_visual(KGV, "2f988fcdc5f3475f4fec")
    V = [header(vid("kghd", 1), "KPI Governance & Readiness", "Performance, data readiness and governance readiness - kept separate, never merged into one score"),
         F.slicer("70f1203a4a98645a87a0", 900, 8, 206, 56, 3000, cref("DimKPI", "KPI_Domain"), "KPI group (domain)", single=False),
         F.slicer("6b2569913c1c6f974736", 1110, 8, 164, 56, 4000, cref("DimWeek", "Week_Label"), "Reporting Week", single=True, preselect=E.WEEK)]
    banner(V, "kg", "Mandatory KPI framework (34 KPIs) NOT loaded: its source was not supplied. This page governs the operational "
                    "KPI catalogue (DimKPI); every count is computed, none assumed.")
    c = Cursor(V, "kg")
    y = c.section("A", "Governance readiness", "Which KPIs are approved for performance rating, and what is pending?")
    mut = {"value_color": MUTED}
    equal_row(V, y, PRIMARY_H, [(vid("kgcd", 1), "KPIs in Catalogue", "KPIs in catalogue", {}),
                                (vid("kgcd", 2), "KPIs Governed for Rating", "Governed for rating", {}),
                                (vid("kgcd", 3), "KPIs Not Rated (Governance)", "Not rated (pending)", mut),
                                (vid("kgcd", 4), "KPIs Not in Governance Log", "Not in governance log", mut),
                                (vid("kgcd", 5), "KPIs Without Approved Direction", "Direction not approved", mut),
                                (vid("kgcd", 6), "KPIs Without Default Target", "No default target", mut),
                                (vid("kgcd", 7), "KPIs Without Data Owner", "No data owner", mut)], 1300)
    c.advance(PRIMARY_H)
    y = c.section("B", "Data readiness", "Is each KPI measurable from an available source this week?")
    V += [E.bar(vid("kgrd", 1), X0, y, 410, 300, 1400, "KPIs by readiness status (KPI Master)", cref("DimKPI", "Readiness_Status"), [("KPIs in Catalogue", "KPIs", NAVY)]),
          E.bar(vid("kgnt", 1), X0 + 410 + PG, y, 410, 300, 1410, "Leading / lagging: catalogue vs governed", cref("DimKPI", "Indicator_Nature"),
                [("KPIs in Catalogue", "In catalogue", GREY), ("KPIs Governed for Rating", "Governed for rating", NAVY)])]
    gx = X0 + 2 * (410 + PG)
    grid_cards(V, gx, y, R - gx, 300, 2, 2, [(vid("kgdt", 0), "KPIs Reported This Week", "KPIs with values this week"),
                                             (vid("kgdt", 1), "KPI Reporting Coverage %", "KPI reporting coverage"),
                                             (vid("kgdt", 2), "Average Data Readiness Score", "Average data-readiness score (KPI Master scale)"),
                                             (vid("kgdt", 3), "KPI Value Completion %", "Value completion (exported rows)")], 1420, value_size=20, label_size=9)
    c.advance(300)
    y = c.section("C", "Performance (governed KPIs only)", "How do rated KPIs perform? Values for KPIs pending governance are suppressed, not estimated.")
    scatter["position"].update({"x": X0, "y": y, "width": 620, "height": 300, "z": 1500, "tabOrder": 1500})
    scatter["visual"]["visualContainerObjects"] = F.container_chrome("Performance map - rated KPIs: achievement (x) vs weekly change (y); not-rated KPIs have no point")
    V += [scatter, E.bar(vid("kgdm", 1), X0 + 620 + PG, y, R - (X0 + 620 + PG), 300, 1510, "KPI groups: catalogue vs governed for rating", cref("DimKPI", "KPI_Domain"),
                         [("KPIs in Catalogue", "In catalogue", GREY), ("KPIs Governed for Rating", "Governed for rating", NAVY)])]
    c.advance(300)
    y = c.section("D", "KPI governance register", "Per KPI: governance state, data state and (only when governed) performance, in separate columns")
    V.append(F.table(vid("kgrg", 1), X0, y, W, 330, 1600, "Operational KPI catalogue - selected week",
                     [(cref("DimKPI", "KPI_Code"), "KPI code"), (cref("DimKPI", "Data_Sheet_KPI_Name"), "KPI"), (cref("DimKPI", "KPI_Domain"), "Group"),
                      (cref("DimKPI", "Indicator_Nature"), "Nature"), (cref("DimKPI", "Readiness_Status"), "Readiness (KPI Master)"),
                      (cref("DimKPI", "Data_Owner"), "Data owner"), (mref("KPI Governance State"), "Governance state"),
                      (mref("KPI Data State (Week)"), "Data state (week)"), (mref("Governed KPI Achievement"), "Achievement (governed only)")],
                     sort=(cref("DimKPI", "KPI_Code"), "Ascending"), colors={"Measure.KPI Governance State": "KPI Governance State Color"}, font=8))
    c.y += 330
    def vis(pj): pj["displayName"] = "KPI Governance & Readiness"; pj.pop("visibility", None)
    return finish(KGV, V, c.y + 12, extra=vis)

# ================================================================ Model Assurance (hidden author page)
def model_assurance():
    def place(vid_, x, y, w, h, z):
        v = E.load_visual(MAP, vid_); v["position"].update({"x": x, "y": y, "width": w, "height": h, "z": z, "tabOrder": z}); return v
    V = [header("b3e7f1a2000000000h01", "Governance & Model Assurance Control Room", "Data quality, source availability and model integrity (author page, hidden in reading view)"),
         E.week_slicer(vid("masw", 1), 1110, 164)]
    banner(V, "ma", "Data-quality and assurance diagnostics. These are NOT operational HSSE performance results. Expected "
                    "baseline: 20 consultants, 99 projects, 12 contractors; conflict counts 0.")
    c = Cursor(V, "ma")
    y = c.section("1", "Source availability", "Are all required sources present with the expected schema?")
    V += [place("cpi23ma000000000c001", X0, y, 202, 230, 1300), place("cpi23ma000000000t001", X0 + 202 + PG, y, R - (X0 + 202 + PG), 230, 1310)]
    c.advance(230)
    y = c.section("2", "Data completeness & reporting coverage", "How complete is the evidence behind the selected week?")
    equal_row(V, y, PRIMARY_H, [(vid("macp", 1), "KPI Value Completion %", "KPI value completion (exported rows)", {}),
                                (vid("macp", 2), "Rated Coverage %", "Rated coverage", {}),
                                (vid("macp", 3), "Reporting Coverage %", "Projects reporting", {}),
                                (vid("macp", 4), "Not Rated Share", "Not-rated share", {"value_color": MUTED}),
                                (vid("macp", 5), "Unassessed Share", "No-assessment share", {"value_color": MUTED}),
                                (vid("macp", 6), "KPI Reporting Coverage %", "KPI reporting coverage", {})], 1400)
    c.advance(PRIMARY_H)
    y = c.section("3", "Entity & semantic-model integrity", "Do keys, identities and inventory counts reconcile?")
    ent = [f"cpi22ma000000000c{i:03d}" for i in range(12)] + [f"b3e7f1a2000000000n0{i}" for i in range(1, 7)]
    wd = round((W - 5 * CG) / 6, 1)
    for i, v_ in enumerate(ent):
        V.append(place(v_, round(X0 + (i % 6) * (wd + CG), 1), y + (i // 6) * (PRIMARY_H + CG), wd, PRIMARY_H, 1500 + i * 10))
    c.advance(3 * PRIMARY_H + 2 * CG)
    y = c.section("4", "Calculation QA gates", "Do governed calculations reconcile with the source and baseline? (expected 0 unless noted)")
    gates = [f"b3e7f1a2000000000g0{i}" for i in range(1, 10)] + ["b3e7f1a2000000000t0s"]
    wd = round((W - 4 * CG) / 5, 1)
    for i, v_ in enumerate(gates):
        V.append(place(v_, round(X0 + (i % 5) * (wd + CG), 1), y + (i // 5) * (PRIMARY_H + CG), wd, PRIMARY_H, 1700 + i * 10))
    c.advance(2 * PRIMARY_H + CG)
    y = c.section("5", "Governance decisions pending", "What must be approved before results can be treated as official?")
    equal_row(V, y, PRIMARY_H, [(vid("magv", 1), "KPIs Governed for Rating", "KPIs governed for rating", {}),
                                (vid("magv", 2), "KPIs Not Rated (Governance)", "KPIs not rated (pending)", {"value_color": MUTED}),
                                (vid("magv", 3), "KPIs Without Approved Direction", "Direction not approved", {"value_color": MUTED}),
                                (vid("magv", 4), "KPIs Without Default Target", "No default target", {"value_color": MUTED})], 1900, width=620)
    V.append(E.note(vid("magv", 9), X0 + 620 + PG, y, R - (X0 + 620 + PG), PRIMARY_H, 1950,
                    "Pending: (1) achievement cap above 100%; (2) KPI- vs project-weighted aggregation; (3) attention thresholds "
                    "(DEMO 60% / 85%); (4) consultant accountability framework; (5) mandatory KPI source; (6) submission cut-off and evidence register.",
                    size=8, color=INK))
    c.advance(PRIMARY_H)
    y = c.section("6", "Reporting limitations", "What must readers know before using these results?")
    V.append(place("b3e7f1a2000000000t0c", X0, y, W, 300, 2000))
    c.y += 300
    def hidden(pj): assert pj.get("visibility") == "HiddenInViewMode"
    return finish(MAP, V, c.y + 12, extra=hidden)

if __name__ == "__main__":
    res = {"Executive Overview": executive(), "Operation Area Performance": regional(), "Project & Contractor Performance": project(),
           "Risk & Exceptions": risk(), "KPI Governance & Readiness": kpi_governance(), "Model Assurance": model_assurance()}
    pp = os.path.join(PAGES, "pages.json"); po = F.load(pp); po["activePageName"] = EXO; F.save(pp, po)
    for k, (n, rem) in res.items(): print(f"{k:<36} visuals={n:<3} removed={rem}")
