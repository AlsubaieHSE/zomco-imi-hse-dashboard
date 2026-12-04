"""V3.3 Executive visual engineering - deterministic layout transformation of the V3.2 report (PBIR).

Scope (V3.3 brief): geometry, formatting and presentation only. The semantic model, Power Query, measures, relationships,
page filters, saved slicer filters, drill-through, page visibility and every visual's field bindings are left as they are,
with ONE documented exception: the Management Focus visual (cpi22000000000000f01) changes presentation type from a single-line
card to a single-cell word-wrapped table bound to the same measure (the card visual cannot wrap its value).
No visual is created or deleted.

Steps
  1. verify the input is the V3.2 report (geometry fingerprint), else refuse;
  2. governed styles: card inner padding 6 px (cardVisual padding.paddingUniform, theme-catalogued), container padding 4 px;
  3. structural row redesigns per page (explicit coordinates, applied bottom-up in V3.2 coordinates);
  4. filter bar (y 76, h 56) for named-entity slicers on Consultant, Project and Risk pages; short-code slicers stay in the header;
  5. height reflow driven by the V3.3 text-fit engine: when a visual needs more height, space is inserted at its bottom edge
     (visuals below move down, visuals spanning or bottom-aligned with that edge stretch), so rows and columns stay aligned;
  6. visible release labels -> V3.3.
Usage: build_v33_layout.py <project_root> <data_root> [--log out.json]
"""
import copy
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "qa"))
import textfit_v33 as TF  # noqa: E402
import v33_inventory as INV  # noqa: E402

V32_GEOMETRY = "d3fd039a21f0ea7c8526a3b96275fa7924c664bc091f8191f7772e37bc968a97"
CARD_PAD = 6
CONTAINER_PAD = 4
FILTER_BAR = (76, 56, 4)    # y, height, gap below


def L(v):
    return {"expr": {"Literal": {"Value": v}}}


class Report:
    def __init__(self, root):
        self.P = glob.glob(os.path.join(root, "*.Report", "definition", "pages"))[0]
        self.order = json.load(open(os.path.join(self.P, "pages.json")))["pageOrder"]
        self.pages, self.vis, self.path = {}, {}, {}
        for pg in self.order:
            self.pages[pg] = json.load(open(os.path.join(self.P, pg, "page.json")))
            self.vis[pg] = {}
            for f in sorted(glob.glob(os.path.join(self.P, pg, "visuals", "*", "visual.json"))):
                v = json.load(open(f))
                self.vis[pg][v["name"]] = v
                self.path[(pg, v["name"])] = f
        self.log = []

    def save(self):
        for pg in self.order:
            json.dump(self.pages[pg], open(os.path.join(self.P, pg, "page.json"), "w"), indent=2, ensure_ascii=False)
            for name, v in self.vis[pg].items():
                json.dump(v, open(self.path[(pg, name)], "w"), indent=2, ensure_ascii=False)

    def find(self, pg, suffix):
        m = [n for n in self.vis[pg] if n.endswith(suffix)]
        if len(m) != 1:
            raise KeyError(f"{pg}: suffix {suffix} matched {m}")
        return self.vis[pg][m[0]]

    def place(self, pg, suffix, x=None, y=None, w=None, h=None, why=""):
        v = self.find(pg, suffix)
        p = v["position"]
        before = {k: p[k] for k in ("x", "y", "width", "height")}
        for k, val in (("x", x), ("y", y), ("width", w), ("height", h)):
            if val is not None:
                p[k] = round(float(val), 1) if isinstance(val, float) else val
        self.log.append({"page": self.pages[pg]["displayName"], "visual": v["name"], "op": "place", "before": before,
                         "after": {k: p[k] for k in ("x", "y", "width", "height")}, "why": why})

    def insert_space(self, pg, Y, d, why=""):
        """Insert d px of vertical space at line Y: visuals at/below Y move down; visuals crossing or ending exactly at Y stretch."""
        moved, stretched = 0, 0
        for v in self.vis[pg].values():
            p = v["position"]
            if p["y"] >= Y:
                p["y"] = round(p["y"] + d, 1)
                moved += 1
            elif p["y"] + p["height"] >= Y:
                p["height"] = round(p["height"] + d, 1)
                stretched += 1
        self.pages[pg]["height"] += d
        self.log.append({"page": self.pages[pg]["displayName"], "op": "insert_space", "Y": Y, "d": d, "moved": moved,
                         "stretched": stretched, "page_height": self.pages[pg]["height"], "why": why})

    def set_obj(self, pg, suffix, section, obj, props, selector=True):
        v = self.find(pg, suffix)
        arr = v["visual"].setdefault(section, {}).setdefault(obj, [{"properties": {}}])
        if selector and section == "objects" and "selector" not in arr[0]:
            arr[0]["selector"] = {"id": "default"}
        arr[0]["properties"].update(props)


# --------------------------------------------------------------------------------------------- governed styles
def governed_styles(R):
    for pg in R.order:
        for v in R.vis[pg].values():
            vt = v["visual"].get("visualType")
            if vt == "cardVisual":
                o = v["visual"].setdefault("objects", {})
                o["padding"] = [{"properties": {"paddingUniform": L(f"{CARD_PAD}D")}, "selector": {"id": "default"}}]
                vco = v["visual"].setdefault("visualContainerObjects", {})
                vco["padding"] = [{"properties": {k: L(f"{CONTAINER_PAD}D") for k in ("left", "right", "top", "bottom")}}]
            elif vt == "textbox" and v["position"]["y"] > 72:
                vco = v["visual"].setdefault("visualContainerObjects", {})
                vco["padding"] = [{"properties": {"left": L("4D"), "right": L("4D"), "top": L("2D"), "bottom": L("2D")}}]
    R.log.append({"op": "governed_styles", "card_padding": CARD_PAD, "container_padding": CONTAINER_PAD,
                  "textbox_padding": "4/4/2/2"})


def header_slicers(R, pg, area=None, week=None, domain=None):
    if domain:
        R.place(pg, domain, x=846, y=8, w=260, h=56, why="header short-code slicer standard: KPI domain (longest value fits)")
    if area:
        R.place(pg, area, x=946, y=8, w=160, h=56, why="header short-code slicer standard: operation area")
    if week:
        R.place(pg, week, x=1110, y=8, w=164, h=56, why="header short-code slicer standard: reporting week")


def filter_bar(R, pg, slicers):
    y, h, gap = FILTER_BAR
    R.insert_space(pg, 76, h + gap, why="filter bar for named-entity slicers (full names readable)")
    for suffix, x, w in slicers:
        R.place(pg, suffix, x=x, y=y, w=w, h=h, why="filter bar: named-entity slicer sized to its longest governed value")


# --------------------------------------------------------------------------------------------- page engineering
def consultant_page(R):
    pg = "a91c7e26b53d405fb183"
    # F (y1038): F1 = consultant Data_Export cards r01-r04; F2 = submission-register cards r05-r09 (own row, sized to states)
    for i, s in enumerate(("000r01", "000r02", "000r03", "000r04")):
        R.place(pg, s, x=12 + i * 315, y=1038, w=311, h=78, why="F1 export family: 4 equal cards")
    R.insert_space(pg, 1118, 82, why="F2 row for submission-register status cards")
    for s, x, w in (("000r05", 12, 220), ("000r06", 236, 220), ("000r07", 460, 248), ("000r08", 712, 220), ("000r09", 936, 332)):
        R.place(pg, s, x=x, y=1120, w=w, h=78, why="F2 register status family: widths sized to the longest legitimate state")
        R.set_obj(pg, s, "objects", "value", {"fontSize": L("10D")})
    # Management focus: single-line card -> single-cell word-wrapped table, same measure, same id
    mf_h = 96
    R.insert_space(pg, 414, mf_h - 50, why="Management Focus wraps over several lines")
    management_focus_table(R, pg, mf_h)
    # B (y250): B1 five equal cards, B2 four equal cards
    for i, s in enumerate(("000b11", "b80021", "b80022", "000b14", "b80023")):
        R.place(pg, s, x=12 + i * 252, y=250, w=248, h=78, why="B1 portfolio performance: 5 equal cards")
    R.insert_space(pg, 330, 82, why="B2 row")
    for i, s in enumerate(("000b16", "b80024", "b80025", "000b19")):
        R.place(pg, s, x=12 + i * 315, y=332, w=311, h=78, why="B2 portfolio performance: 4 equal cards")
    # A (y148): A1 identity region (full consultant name), A2 coverage cards
    R.insert_space(pg, 226, 78, why="A2 row: profile split into identity row and coverage row")
    R.place(pg, "000a01", x=12, y=148, w=620, h=74, why="consultant identity region: full name of all 20 consultants and all selection states")
    R.set_obj(pg, "000a01", "objects", "value", {"fontSize": L("16D")})
    R.place(pg, "000a02", x=636, y=148, w=250, h=74, why="identity row")
    R.place(pg, "000a03", x=890, y=148, w=150, h=74, why="identity row")
    R.place(pg, "000a08", x=1044, y=148, w=224, h=74, why="identity row")
    for s, x, w in (("000a04", 12, 235), ("000a05", 251, 235), ("000a06", 490, 235), ("000a07", 729, 235), ("000a09", 968, 300)):
        R.place(pg, s, x=x, y=226, w=w, h=74, why="A2 coverage: 4 equal cards + reporting-status card sized to its longest state")
    header_slicers(R, pg, area="b80002", week="b80004")
    filter_bar(R, pg, [("b80003", 12, 416), ("000s05", 432, 416), ("000s06", 852, 416)])


def management_focus_table(R, pg, h):
    v = R.find(pg, "000f01")
    vis = v["visual"]
    proj = vis["query"]["queryState"].pop("Data")
    vis["query"]["queryState"]["Values"] = proj
    vis["visualType"] = "tableEx"
    vis["objects"] = {
        "columnHeaders": [{"properties": {"fontColor": {"solid": {"color": L("'#0B3A5B'")}}, "bold": L("true"), "wordWrap": L("true"),
                                          "fontSize": L("9D")}}],
        "values": [{"properties": {"fontSize": L("10D"), "wordWrap": L("true")}}],
        "total": [{"properties": {"totals": L("false")}}]}
    vco = vis.setdefault("visualContainerObjects", {})
    vco["border"] = [{"properties": {"show": L("true"), "radius": L("12D"), "width": L("1D"),
                                     "color": {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": 2, "Percent": 0.6}}}}}}}]
    vco["padding"] = [{"properties": {k: L("4D") for k in ("left", "right", "top", "bottom")}}]
    R.place(pg, "000f01", h=h, why="Management Focus: presentation type card -> single-cell wrapped table (same measure binding)")
    R.log.append({"page": R.pages[pg]["displayName"], "visual": v["name"], "op": "presentation_type_change",
                  "from": "cardVisual (role Data)", "to": "tableEx (role Values)", "measure": "Management Focus",
                  "why": "cardVisual has no value word-wrap; up to five prompts cannot fit one line"})


def project_page(R):
    pg = "c162e60030ed50058770"
    # C (y438): KPI-domain chart widened for 'Emergency and Crisis Management'; six cards re-gridded 3 x 192
    chart = [n for n, v in R.vis[pg].items() if v["visual"].get("visualType") == "clusteredBarChart"][0]
    R.place(pg, chart, x=12, y=438, w=668, h=250, why="KPI-domain category labels need ~197 px at 9 pt")
    rc = sorted([n for n, v in R.vis[pg].items() if v["visual"].get("visualType") == "cardVisual" and v["position"]["y"] in (438, 438.0, 565, 565.0)],
                key=lambda n: (R.vis[pg][n]["position"]["y"], R.vis[pg][n]["position"]["x"]))
    for i, n in enumerate(rc):
        R.place(pg, n, x=684 + (i % 3) * 196, y=438 + (i // 3) * 127, w=192, h=123, why="recurrence cards: 3 x 2 equal grid")
    # A2 (y226): consultant card wide enough for two concatenated full names
    a2 = sorted([n for n, v in R.vis[pg].items() if v["visual"].get("visualType") == "cardVisual" and v["position"]["y"] == 226],
                key=lambda n: R.vis[pg][n]["position"]["x"])
    for n, x, w in zip(a2, (12, 396, 892), (380, 492, 376)):
        R.place(pg, n, x=x, w=w, why="A2: consultant card holds two full consultant names (CONCATENATEX state)")
    # banner: project-in-focus card joins the filter bar; provenance spans the banner row
    focus = [n for n, v in R.vis[pg].items() if v["position"]["y"] == 76 and v["position"]["x"] == 12][0]
    prov = [n for n, v in R.vis[pg].items() if v["position"]["y"] == 76 and v["position"]["x"] == 636][0]
    header_slicers(R, pg, area="b80002", week="b80004")
    filter_bar(R, pg, [("b80003", 12, 620)])
    R.place(pg, focus, x=636, y=76, w=632, h=56, why="project-in-focus identity sits beside the project slicer")
    R.place(pg, prov, x=12, w=1256, why="provenance banner spans the banner row")


def risk_page(R):
    pg = "c4f21cceb79835b9c77e"
    # C (y516): four 308-px bar charts cannot show full project / contractor / department names -> 3 rows
    R.place(pg, "0000b2", x=12, y=516, w=1256, h=250, why="ranked projects: full project names (up to 56 chars)")
    R.insert_space(pg, 770, 508, why="exception concentration: contractor row + department/area row")
    contractor = [n for n, v in R.vis[pg].items() if v["visual"].get("visualType") == "clusteredBarChart" and n.endswith("000001")][0]
    department = [n for n, v in R.vis[pg].items() if v["visual"].get("visualType") == "clusteredBarChart" and n.endswith("000002")][0]
    R.place(pg, contractor, x=12, y=770, w=1256, h=250, why="contractor display names in full")
    R.place(pg, department, x=12, y=1024, w=716, h=250, why="department names in full")
    R.place(pg, "0000b1", x=732, y=1024, w=536, h=250, why="area share (codes)")
    header_slicers(R, pg, area="0000s2", week="0000s4")
    filter_bar(R, pg, [("0000s1", 12, 620), ("0000s3", 636, 632)])


def area_page(R):
    pg = "1d14f92274e72e0e1204"
    # D (y858): departments + projects tables side by side; KPI-domain chart on its own full-width row
    R.place(pg, "x23oadp0000000000001", x=12, y=858, w=620, h=250, why="D1 departments table")
    R.place(pg, "a0c1e2000000000000p1", x=636, y=858, w=632, h=250, why="D1 projects table (drill-through source)")
    R.insert_space(pg, 1112, 224, why="D2 row: KPI-domain chart wide enough for full domain names")
    R.place(pg, "x23oadm0000000000001", x=12, y=1112, w=1256, h=220, why="KPI-domain category labels in full")


def kpi_gov_page(R):
    pg = "e2e87abe0a37b616f881"
    R.place(pg, "2f988fcdc5f3475f4fec", x=12, w=580, why="make room for the KPI-domain bar chart")
    R.place(pg, "x23kgdm0000000000001", x=596, w=672, why="KPI-domain category labels need ~197 px")
    header_slicers(R, pg, domain="5a87a0", week="974736")


def release_labels(R):
    n = 0
    for pg in R.order:
        for v in R.vis[pg].values():
            if v["visual"].get("visualType") != "textbox" or v["position"]["y"] != 0:
                continue
            paras = v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]
            run = paras[1]["textRuns"][-1]
            if "Release V2.4" in run["value"]:
                run["value"] = run["value"].replace("Release V2.4", "Release V3.3")
            elif "Release" not in run["value"]:
                run["value"] += "  |  Release V3.3"
            n += 1
    R.log.append({"op": "release_labels", "headers": n, "label": "Release V3.3"})


# --------------------------------------------------------------------------------------------- text-fit reflow
def reflow(R, ctx, max_iter=400):
    for pg in R.order:
        for _ in range(max_iter):
            worst = None
            for v in R.vis[pg].values():
                for it in TF.check_visual(v, ctx):
                    if it["status"] == "FAIL" and it["grow_px"] > 0:
                        p = v["position"]
                        key = (p["y"] + p["height"], p["y"])
                        if worst is None or key < worst[0]:
                            worst = (key, v, it["grow_px"])
            if worst is None:
                break
            (_, v, g) = worst
            p = v["position"]
            d = int(math.ceil(g / 2.0) * 2)
            R.insert_space(pg, p["y"] + p["height"], d, why=f"text-fit reflow: {v['name']} needs {g} px more height")
        else:
            raise RuntimeError("reflow did not converge on " + pg)


def main():
    root, data_root = sys.argv[1], sys.argv[2]
    log_path = sys.argv[sys.argv.index("--log") + 1] if "--log" in sys.argv else None
    fp = INV.inventory(root)["fingerprints"]["report_geometry"]
    if fp != V32_GEOMETRY:
        sys.exit(f"REFUSED: input geometry {fp[:12]} is not the V3.2 report ({V32_GEOMETRY[:12]}); restore V3.2 first")
    R = Report(root)
    governed_styles(R)
    consultant_page(R)
    project_page(R)
    risk_page(R)
    area_page(R)
    kpi_gov_page(R)
    release_labels(R)
    reflow(R, TF.context(root, data_root))
    R.save()
    if log_path:
        json.dump(R.log, open(log_path, "w"), indent=1, ensure_ascii=False)
    print("operations", len(R.log), "page heights", {R.pages[p]["displayName"]: R.pages[p]["height"] for p in R.order})


if __name__ == "__main__":
    main()
