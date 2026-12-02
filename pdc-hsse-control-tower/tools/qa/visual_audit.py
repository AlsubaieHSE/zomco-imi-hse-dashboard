"""Visual geometry + static text-fit audit for every report page -> VISUAL_GEOMETRY_AUDIT.json.

Geometry (static, decisive): off-canvas, overlaps (header-band overlays excluded), margins 12/1268, card-row height and
width consistency, horizontal gap consistency, section-label alignment, vertical rhythm, obstructed slicers.
Text fit (static, predictive only): a predicted overflow is FAIL; a predicted fit is REQUIRES DESKTOP VALIDATION.
Usage: visual_audit.py <project_root> <out.json>
"""
import json, glob, os, sys, math, collections

root, out = sys.argv[1], sys.argv[2]
P = glob.glob(os.path.join(root, "*.Report", "definition", "pages"))[0]
GLYPH, PT = 0.55, 1.333
FROZEN = "a91c7e26b53d405fb183"
# Rows whose unequal widths are an intentional, documented hierarchy (page id, y)
ASYMMETRIC_ROWS = {(FROZEN, 148): "Profile row: name > company > id (identity hierarchy) - approved design",
                   ("c162e60030ed50058770", 76): "Banner row: project-in-focus 620 + provenance 632 = approved banner geometry (note 620 / provenance 632)"}

# Worst-case text per text-returning measure (derived from the DAX string templates + long realistic entity names)
WORST = {
    "Consultant Display Name": "Abdulrahman Mohammed Al-Shehri", "Consultant Company Display": "Dar Al-Handasah Engineering Consultants",
    "Consultant ID Display": "CNS-20", "Operation Areas Covered": "COA, EOA, SOA, WOA", "Reporting Week Display": "Week key 202639",
    "Portfolio Reporting Status": "All reporting; 1,234 values missing", "Performance Trend": "No comparable prior week",
    "Submission Coverage Display": "No register rows for week", "Input Completion Display": "Required inputs not stated",
    "Evidence Completeness Display": "Evidence requirement not stated", "Locally Ready Display": "No register rows for week",
    "Late Submissions Display": "Not Defined - Submission Cut-off Pending",
    "Data Provenance Status": "DEMO / SYNTHETIC SOURCE (Demo_Flag = DEMO) - illustrative, not verified performance",
    "Management Focus": "Review 12 project(s) breaching the provisional attention rule  |  Investigate 1,234 KPI(s) Critical in consecutive weeks  |  "
                        "12 project(s) deteriorating like-for-like  |  Request 1,234 missing KPI value(s) before validation  |  "
                        "Evidence & submission assurance cannot be confirmed (register not connected)",
    "Portfolio Status Headline": "Week key 202639:  achievement 100.0%  (+12.3 pp like-for-like)  |  critical rate 100.0%  |  99 of 99 projects require attention (provisional rule)",
    "Ctx Achievement": "Prior week 100.0%  |  KPI-weighted", "Ctx Change": "Raw +12.3 pp  |  coverage 100%",
    "Ctx YTD": "Weeks 1-52 of 2026  |  KPI-weighted", "Ctx On Target": "12,177 of 12,177 rated assessments",
    "Ctx Critical": "12,177 critical  |  +1,234 vs prior week", "Ctx Exceptions": "12,177 at risk + critical",
    "Ctx Attention": "of 99 projects  |  provisional rule", "Ctx Coverage": "12,177 rated of 12,177 exported rows",
    "Project Display": "All projects in scope (99) - select or drill through to one", "Project Contract Display": "PDC-2026-CNT-00123",
    "Project Contractor Display": "Al-Fanar Construction & Maintenance Company", "Project Consultant Display": "Abdulrahman Mohammed Al-Shehri",
    "Project Area Display": "Not in source", "Project Department Display": "Maintenance & Operations Engineering Department",
    "Submission Register Connected": "False", "Attention Status": "Within thresholds",
}
NUMERIC_WORST = 7          # e.g. "100.0%", "-12.3", "12,177"

# V2.4.1: entity-name measures are assessed against the LONGEST governed name in the entity master (or the earlier, longer
# assumption if that is longer) - so a longer name in the master can never slip past the text-fit gate.
ENTITY_WORST_SOURCE = {"Consultant Display Name": ("consultants_master.csv", "Consultant_Name"),
                       "Project Consultant Display": ("consultants_master.csv", "Consultant_Name"),
                       "Project Contractor Display": ("contractors_master.csv", "Contractor_Display_Name"),
                       "Project Department Display": ("departments_master.csv", "Department_Name"),
                       "Project Display": ("project_name_catalogue.csv", "Project_Name")}
def _longest_in_master(fn, col):
    import csv
    try:
        with open(os.path.join(root, "entity_master", fn), encoding="utf-8") as f:
            return max((r[col] for r in csv.DictReader(f) if r.get(col)), key=len, default="")
    except OSError:
        return ""
ENTITY_WORST = {}
for _m, (_fn, _col) in ENTITY_WORST_SOURCE.items():
    _v = _longest_in_master(_fn, _col); ENTITY_WORST[_m] = {"master_longest": _v, "file": _fn, "previous_assumption": WORST.get(_m, "")}
    if len(_v) > len(WORST.get(_m, "")): WORST[_m] = _v

def px(text, pt): return len(text) * pt * PT * GLYPH
def lit(o, default=None):
    try: return o["expr"]["Literal"]["Value"]
    except Exception: return default
def pt_of(v, default): return float(str(v).rstrip("D")) if v is not None else default

results = {}
for page in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
    pj = json.load(open(os.path.join(P, page, "page.json")))
    vs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(P, page, "visuals", "*", "visual.json")))]
    W, H = pj["width"], pj["height"]
    G, T = [], []          # geometry findings, text findings
    def g(check, status, detail): G.append({"check": check, "status": status, "detail": detail})
    pos = {v["name"]: v["position"] for v in vs}; typ = {v["name"]: v["visual"].get("visualType") for v in vs}
    hdr = lambda p: p["y"] < 72
    # off-canvas
    off = [n for n, p in pos.items() if p["x"] < 0 or p["y"] < 0 or p["x"] + p["width"] > W + 0.5 or p["y"] + p["height"] > H + 0.5]
    g("Off-canvas elements", "PASS" if not off else "FAIL", off or "none")
    # margins
    body = {n: p for n, p in pos.items() if not hdr(p)}
    if body:
        l = min(p["x"] for p in body.values()); r = max(p["x"] + p["width"] for p in body.values())
        g("Outer margins 12 px / right edge 1268", "PASS" if abs(l - 12) < 0.6 and abs(r - 1268) < 0.6 else "FAIL", f"left={l}, right={round(r, 1)}")
        stray = [n for n, p in body.items() if p["x"] < 11.5 or p["x"] + p["width"] > 1268.6]
        g("All body visuals inside the content area", "PASS" if not stray else "FAIL", stray or "none")
    # overlaps
    ov = []
    names = list(pos)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            p, q = pos[a], pos[b]
            ix = min(p["x"] + p["width"], q["x"] + q["width"]) - max(p["x"], q["x"])
            iy = min(p["y"] + p["height"], q["y"] + q["height"]) - max(p["y"], q["y"])
            if ix > 0.5 and iy > 0.5 and not (hdr(p) and hdr(q)):
                ov.append(f"{a} x {b}")
    g("Unintended overlaps (header-band overlays excluded)", "PASS" if not ov else "FAIL", ov or "none")
    # slicers obstructed
    obs = [s for s in names if typ[s] == "slicer" and any(
        o != s and typ[o] != "textbox" and min(pos[s]["x"] + pos[s]["width"], pos[o]["x"] + pos[o]["width"]) - max(pos[s]["x"], pos[o]["x"]) > 0.5
        and min(pos[s]["y"] + pos[s]["height"], pos[o]["y"] + pos[o]["height"]) - max(pos[s]["y"], pos[o]["y"]) > 0.5 for o in names)]
    g("Slicers unobstructed", "PASS" if not obs else "FAIL", obs or "none")
    # header band slicers aligned
    hs = [pos[n] for n in names if typ[n] == "slicer"]
    if hs:
        g("Header slicers aligned (y 8, height 56)", "PASS" if all(p["y"] == 8 and p["height"] == 56 for p in hs) else "FAIL",
          sorted({(p["y"], p["height"]) for p in hs}))
    # card rows
    rows = collections.defaultdict(list)
    for n in names:
        if typ[n] == "cardVisual" and not hdr(pos[n]): rows[pos[n]["y"]].append(n)
    row_issues = []
    for y, ns in sorted(rows.items()):
        ns.sort(key=lambda n: pos[n]["x"])
        hs_ = {pos[n]["height"] for n in ns}
        # cards stacked in a column sharing y are fine; only compare cards that are horizontally adjacent
        if len(hs_) > 1: row_issues.append(f"y={y}: mixed heights {sorted(hs_)}")
        ws = {round(pos[n]["width"], 1) for n in ns}
        if len(ns) > 1 and len(ws) > 1 and (page, y) not in ASYMMETRIC_ROWS: row_issues.append(f"y={y}: unequal widths {sorted(ws)}")
        gaps = {round(pos[b]["x"] - pos[a]["x"] - pos[a]["width"], 1) for a, b in zip(ns, ns[1:])}
        if len(gaps) > 1: row_issues.append(f"y={y}: unequal gaps {sorted(gaps)}")
    g("Card rows: equal heights, equal widths (unless documented), equal gaps", "PASS" if not row_issues else "FAIL",
      row_issues or f"{len(rows)} rows consistent" + (f"; documented asymmetric: {[v for (pg, _), v in ASYMMETRIC_ROWS.items() if pg == page]}" if any(pg == page for pg, _ in ASYMMETRIC_ROWS) else ""))
    # section labels + vertical rhythm
    labels = sorted([n for n in names if typ[n] == "textbox" and pos[n]["height"] == 22 and not hdr(pos[n])], key=lambda n: pos[n]["y"])
    bad_lbl = [n for n in labels if pos[n]["x"] != 12 or round(pos[n]["width"]) != 1256]
    g("Section labels start at x=12, full content width", "PASS" if not bad_lbl else "FAIL", bad_lbl or f"{len(labels)} labels")
    rhythm = []
    for n in labels:
        above = [pos[o]["y"] + pos[o]["height"] for o in names if o != n and pos[o]["y"] + pos[o]["height"] <= pos[n]["y"] + 0.5 and not hdr(pos[o])]
        if above:
            gap = round(pos[n]["y"] - max(above), 1)
            if gap < 4 or gap > 12: rhythm.append(f"{n}: gap {gap}px above section label")
        first = [o for o in names if abs(pos[o]["y"] - (pos[n]["y"] + 22)) < 0.6]
        if not first: rhythm.append(f"{n}: no content starts directly under the label")
    g("Vertical rhythm (4-12 px between blocks; content starts under each label)", "PASS" if not rhythm else "FAIL", rhythm or "consistent")

    # ---------------- text fit (predictive)
    def t(vname, element, text, status, detail): T.append({"visual": vname, "element": element, "text": text[:90], "status": status, "detail": detail})
    for v in vs:
        n, p, vt = v["name"], v["position"], v["visual"].get("visualType")
        vco = v["visual"].get("visualContainerObjects", {})
        if vt == "cardVisual":
            o = v["visual"]["objects"]
            vpt = pt_of(lit(o["value"][0]["properties"].get("fontSize")), 27)
            lpt = pt_of(lit(o["label"][0]["properties"].get("fontSize")), 12)
            for pr in v["visual"]["query"]["queryState"]["Data"]["projections"]:
                m = pr["field"].get("Measure", {}).get("Property", "")
                small = any(k in m for k in ("Projects", "Departments", "Consultant IDs", "Contractors", "KPIs Without", "KPIs Not", "Sources Not"))
                worst = WORST.get(m, "8" * (3 if small and "%" not in m else 6))
                need, avail = px(worst, vpt), p["width"] - 16
                t(n, f"card value [{m}] {int(vpt)}pt", worst, "FAIL" if need > avail else "REQUIRES DESKTOP VALIDATION",
                  f"needs ~{int(need)} px on ONE line, {int(avail)} px available")
                lab = pr.get("displayName", m)
                value_h = vpt * PT * 1.25; line_h = lpt * PT * 1.35
                lines = max(1, int((p["height"] - 8 - value_h) // line_h))
                need_lines = math.ceil(px(lab, lpt) / avail) if avail > 0 else 99
                t(n, f"card label {int(lpt)}pt (wraps)", lab, "FAIL" if need_lines > lines else "REQUIRES DESKTOP VALIDATION",
                  f"needs {need_lines} line(s), ~{lines} available")
        elif vt == "slicer":
            hd = v["visual"]["objects"].get("header", [{}])[0].get("properties", {})
            txt = lit(hd.get("text"), "''").strip("'")
            need, avail = px(txt, 10), p["width"] - 28
            t(n, "slicer header 10pt (single line)", txt, "FAIL" if need > avail else "REQUIRES DESKTOP VALIDATION", f"~{int(need)} of {int(avail)} px")
        elif vt == "textbox":
            paras = v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]
            need_h, lines_needed = 0.0, 0
            for para in paras:
                w_px = sum(px(r["value"], pt_of(r["textStyle"]["fontSize"].rstrip("pt"), 10)) for r in para["textRuns"])
                ln = max(1, math.ceil(w_px / max(1, p["width"] - 16))); lines_needed += ln
                ppt = max(pt_of(r["textStyle"]["fontSize"].rstrip("pt"), 10) for r in para["textRuns"])
                need_h += ln * ppt * PT * 1.3
            txt = " / ".join("".join(r["value"] for r in para["textRuns"]) for para in paras)
            t(n, "textbox (wraps)", txt, "FAIL" if need_h > p["height"] - 4 else "REQUIRES DESKTOP VALIDATION",
              f"{lines_needed} line(s) need ~{int(need_h)} px of {p['height']} px")
        if vco.get("title"):
            tt = lit(vco["title"][0]["properties"].get("text"), "''").strip("'")
            tpt = pt_of(lit(vco["title"][0]["properties"].get("fontSize")), 11)
            if tt:
                lines = math.ceil(px(tt, tpt) / max(1, p["width"] - 20))
                t(n, f"{vt} title {int(tpt)}pt (theme titleWrap)", tt, "FAIL" if lines > 2 else "REQUIRES DESKTOP VALIDATION",
                  f"wraps to {lines} line(s)")
        if vt == "pageNavigator":
            t(n, "page navigator buttons", "Consultant Performance Intelligence", "FAIL",
              "fixed-width buttons; long page names truncate (matches the reported 'Consultant Perform...')")
    gs = [x["status"] for x in G]; ts = [x["status"] for x in T]
    results[page] = {"displayName": pj["displayName"], "frozen": page == FROZEN, "canvas": f"{W}x{H} {pj.get('displayOption')}",
                     "visuals": len(vs), "geometry": G, "geometry_status": "FAIL" if "FAIL" in gs else "PASS",
                     "text_fit_predicted_truncations": sum(1 for s in ts if s == "FAIL"),
                     "text_fit_items_requiring_desktop_validation": sum(1 for s in ts if s != "FAIL"),
                     "text_fit": T,
                     "rendered_text_status": "REQUIRES DESKTOP VALIDATION"}
doc = {"title": "VISUAL_GEOMETRY_AUDIT", "method": "Static analysis of PBIR visual.json. Geometry results are decisive. Text-fit uses "
       "Segoe UI average glyph width (0.55 x pt x 1.333 px): a predicted overflow is FAIL; a predicted fit is REQUIRES DESKTOP VALIDATION "
       "- rendered text, ellipses and dynamic values can only be confirmed in Power BI Desktop.", "pages": results}
json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False)
for k, r in results.items():
    print(f"{r['displayName'][:36]:<36} geometry={r['geometry_status']:<4} predicted truncations={r['text_fit_predicted_truncations']:<3} "
          f"{'(FROZEN)' if r['frozen'] else ''}")
    for x in r["geometry"]:
        if x["status"] == "FAIL": print("    GEOM FAIL:", x["check"], "->", str(x["detail"])[:200])
