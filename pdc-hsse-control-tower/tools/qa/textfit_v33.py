"""V3.3 static text-fit audit (predictive, not a rendering).

Differences from the V2.4 estimate (flat 0.55 x pt glyph width):
  * real glyph advances of Liberation Sans (metric-compatible with Arial; Segoe UI / Segoe UI Semibold / DIN, which Power BI
    uses, are equal or narrower for Latin text) x SAFETY;
  * the real insets of the new card visual: container padding (visualContainerObjects.padding, default 5) + card padding
    (objects.padding.paddingUniform, theme default 12) on each side;
  * worst-case text = EVERY legitimate state of each text measure (all SWITCH branches of its DAX) combined with the LONGEST
    governed entity values of the V3.2 data root (20 consultants, 99 projects, 12 contractors, departments, areas, KPI names)
    and the largest legitimate numbers of the dataset;
  * slicers: header text AND the longest selectable item / "Multiple selections" in the dropdown box;
  * bar-chart category axes bound to long entity names; textboxes word-wrapped with real metrics.

Status: FAIL = predicted not to fit; PASS (predicted) = fits by this model; Power BI Desktop rendering is NOT TESTED here.
Usage: textfit_v33.py <project_root> <data_root> <out.json>      importable: audit(root, data_root) -> dict
"""
import csv
import glob
import json
import math
import os
import re
import sys

from PIL import ImageFont

FONT_DIR = "/usr/share/fonts/truetype/liberation"
SAFETY = 1.03
PX_PER_PT = 96 / 72
_fonts = {}


def font(pt, bold):
    k = (round(pt * 4) / 4, bold)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(FONT_DIR, "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
                                       size=max(1, round(pt * PX_PER_PT * 4)))
    return _fonts[k]


def width(text, pt, bold=False):
    """Rendered width in px at 100% canvas scale (font loaded at 4x size for sub-pixel accuracy)."""
    return font(pt, bold).getlength(str(text)) / 4 * SAFETY


def wrap_lines(text, pt, bold, avail):
    """Greedy word wrap; a single word wider than the line counts as overflow (returns inf)."""
    lines = 0
    for para in str(text).split("\n"):
        cur = ""
        lines += 1
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if width(t, pt, bold) <= avail:
                cur = t
            else:
                if width(w, pt, bold) > avail:
                    return math.inf
                lines += 1
                cur = w
    return lines


def lit(o, default=None):
    try:
        return o["expr"]["Literal"]["Value"]
    except Exception:
        return default


def num(v, default):
    if v is None:
        return default
    return float(str(v).rstrip("DLdl").strip("'"))


# ------------------------------------------------------------------------------------------------ worst-case catalogue
def _col(path, col):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return [r[col] for r in csv.DictReader(f) if r.get(col)]
    except (OSError, KeyError):
        return []


def entity_values(project_root, data_root):
    m = os.path.join(data_root, "master")
    em = os.path.join(project_root, "entity_master")
    pick = lambda fn, col: _col(os.path.join(m, fn), col) or _col(os.path.join(em, fn), col)  # noqa: E731
    kpi_names, domains = [], []
    try:
        import openpyxl
        ws = openpyxl.load_workbook(os.path.join(data_root, "source", "PDC_KPI_Dashboard_DEMO.xlsx"), read_only=True)["01 KPI Master"]
        rows = list(ws.iter_rows(values_only=True))
        h = list(rows[4])
        for r in rows[5:]:
            d = dict(zip(h, r))
            if d.get("KPI_Code"):
                kpi_names.append(str(d.get("Data_Sheet_KPI_Name") or ""))
                domains.append(str(d.get("KPI_Domain") or ""))
    except Exception:
        pass
    ev = {"consultant": pick("consultants_master.csv", "Consultant_Name"),
          "consultant_short": pick("consultants_master.csv", "Consultant_Short_Name"),
          "project": pick("projects_master.csv", "Project_Name"),
          "project_short": pick("projects_master.csv", "Project_Short_Name"),
          "contractor": pick("contractors_master.csv", "Contractor_Display_Name"),
          "contractor_short": pick("contractors_master.csv", "Contractor_Short_Name"),
          "department": pick("departments_master.csv", "Department_Name"),
          "area_code": pick("operation_areas_master.csv", "Operation_Area_Code"),
          "area_name": pick("operation_areas_master.csv", "Operation_Area_Name"),
          "contract_no": pick("projects_master.csv", "Contract_No"),
          "kpi_name": kpi_names, "kpi_domain": sorted(set(domains)),
          "week_label": [f"Week{w}" for w in range(1, 53)], "consultant_id": [f"CNS-{i:02d}" for i in range(1, 21)]}
    return ev


# largest legitimate numbers in the V3.2 dataset (474,903 rows; 12,177 per week; 99 projects; 8,514 required inputs)
N = {"rows_all": "474,903", "rows_week": "12,177", "projects": "99", "required": "8,514"}
NUMERIC = {"0.0%": ["100.0%", "-100.0%", "999.9%"], "0%": ["100%"], "#,0": [N["rows_all"]], "0": ["12177"],
           "+0.0;-0.0;0.0": ["+100.0", "-100.0"], "+#,0;-#,0;0": ["+12,177", "-12,177"], "0.0": ["100.0"], "0.00": ["100.00"]}


def measure_candidates(m, ev, fmt):
    """Every legitimate rendered state of a card measure (DAX branches x entity values x largest numbers)."""
    C, A = ev["consultant"], ev["area_code"]
    ctx = {
        "Consultant Display Name": C + ["Multiple consultants selected", "All consultants - select one"],
        "Consultant Company Display": ["Not provided in source", "-"],
        "Consultant ID Display": ev["consultant_id"] + ["-"],
        "Operation Areas Covered": [", ".join(sorted(A))],
        "Reporting Week Display": ev["week_label"] + ["Week key 202652"],
        "Portfolio Reporting Status": ["No export rows for week", "No KPI values entered", "All projects reporting, complete",
                                       f"All reporting; {N['rows_week']} values missing", "98 of 99 projects reporting"],
        "Performance Trend": ["No comparable prior week", "Deteriorating", "Improving", "Stable"],
        "Submission Coverage Display": ["Source Not Connected", "No register rows for week", "100.0% (99/99)"],
        "Input Completion Display": ["Source Not Connected", "No register rows for week", "Required inputs not stated",
                                     f"100.0% ({N['required']}/{N['required']})"],
        "Evidence Completeness Display": ["Source Not Connected", "No register rows for week", "Evidence requirement not stated",
                                          f"100.0% ({N['required']}/{N['required']})"],
        "Locally Ready Display": ["Source Not Connected", "No register rows for week", "99 of 99 projects"],
        "Late Submissions Display": ["Not Defined - Submission Cut-off Pending", "Source Not Connected",
                                     "Not measurable - no submission timestamps", "99 late"],
        "Data Provenance Status": ["DEMO / SYNTHETIC SOURCE (Demo_Flag = DEMO) - illustrative, not verified performance",
                                   "Demo_Flag not set - provenance unverified"],
        "Management Focus": [" | ".join(["Review 99 project(s) breaching the provisional attention rule",
                                         f"Investigate {N['rows_week']} KPI(s) Critical in consecutive weeks",
                                         "99 project(s) deteriorating like-for-like",
                                         f"Request {N['rows_week']} missing KPI value(s) before validation",
                                         "Evidence & submission assurance cannot be confirmed (register not connected)"]),
                             "No exception prompts for this selection"],
        "Portfolio Status Headline": ["Week52: achievement 999.9% (-100.0 pp like-for-like) | critical rate 100.0% | 99 of 99 projects "
                                      "require attention (provisional rule)",
                                      "Week52: achievement 999.9% (no comparable prior week) | critical rate 100.0% | 99 of 99 projects "
                                      "require attention (provisional rule)", "No KPI rows for the selected week"],
        "Ctx Achievement": ["Prior week 999.9% | KPI-weighted", "Prior week n/a | KPI-weighted"],
        "Ctx Attention": ["of 99 projects | provisional rule"],
        "Ctx Change": ["Raw -100.0 pp | coverage 100%", "Raw n/a pp | coverage n/a"],
        "Ctx Coverage": [f"{N['rows_week']} rated of {N['rows_week']} exported rows"],
        "Ctx Critical": [f"{N['rows_week']} critical | -{N['rows_week']} vs prior week"],
        "Ctx Exceptions": [f"{N['rows_week']} at risk + critical"],
        "Ctx On Target": [f"{N['rows_week']} of {N['rows_week']} rated assessments"],
        "Ctx YTD": ["Weeks 1-52 of 2026 | KPI-weighted"],
        "Project Display": ev["project"] + ["All projects in scope (99) - select or drill through to one"],
        "Project Contract Display": ev["contract_no"] + ["Not in source", "-"],
        "Project Contractor Display": ev["contractor"] + ["Not in source", "-"],
        "Project Consultant Display": ev["consultant"] + [", ".join(sorted(C, key=len)[-2:]), "Not reported this week", "-"],
        "Project Area Display": A + ["Not in source", "-"],
        "Project Department Display": ev["department"] + ["Not in source", "-"],
    }
    if m in ctx:
        return ctx[m], "text"
    return NUMERIC.get(fmt, ["12,177", "100.0%"]) + ["(Blank)"], "numeric"


def measure_formats(root):
    src = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(root, "*.SemanticModel", "definition", "tables", "*.tmdl")))
    out = {}
    for mm in re.finditer(r"\n\tmeasure (?:'([^']+)'|([^\s=]+))\s*=(.*?)(?=\n\tmeasure |\n\tcolumn |\n\tpartition |\Z)", src, re.S):
        f = re.search(r"\n\t\tformatString: (.*)", mm.group(3))
        out[mm.group(1) or mm.group(2)] = f.group(1).strip() if f else None
    return out


SLICER_FIELD = {"Consultant_Name": "consultant", "Project_Name": "project", "Contractor_Name": "contractor", "Department": "department",
                "Operating_Area": "area_code", "Week_Label": "week_label", "KPI_Domain": "kpi_domain",
                "Project_Short_Name": "project_short", "Contractor_Short_Name": "contractor_short"}
AXIS_FIELD = dict(SLICER_FIELD, **{"Data_Sheet_KPI_Name": "kpi_name", "Week_No": None, "KPI_Code": None, "Indicator_Nature": None,
                                    "Readiness_Status": None})
BAR_TYPES = {"clusteredBarChart", "barChart", "hundredPercentStackedBarChart"}
BAR_AXIS_SHARE = 0.30     # share of a bar chart's width given to category labels before Power BI truncates them (model)


def context(root, data_root):
    return {"ev": entity_values(root, data_root), "fmts": measure_formats(root)}


def check_visual(v, ctx):
    """Predicted fit items of one visual. Height-type FAILs carry grow_px = extra height that would make them fit."""
    ev, fmts = ctx["ev"], ctx["fmts"]
    items = []

    def add(element, text, need, avail, unit, ok, note="", grow=0.0):
        items.append({"visual": v["name"], "type": v["visual"].get("visualType"), "element": element, "worst_text": str(text)[:160],
                      "need": round(need, 1) if need != math.inf else "word wider than line", "available": round(avail, 1),
                      "unit": unit, "status": "PASS (predicted)" if ok else "FAIL", "note": note,
                      "grow_px": 0 if ok else math.ceil(grow)})
    vis = v.get("visual", {})
    vt = vis.get("visualType")
    p = v["position"]
    vco = vis.get("visualContainerObjects", {})
    cpad = vco.get("padding", [{}])[0].get("properties", {})
    pl, pr_, pt_, pb = (num(lit(cpad.get(k)), 5) for k in ("left", "right", "top", "bottom"))
    if vt == "cardVisual":
        o = vis.get("objects", {})
        ipad = num(lit(o.get("padding", [{}])[0].get("properties", {}).get("paddingUniform")), 12)
        vpt = num(lit(o.get("value", [{}])[0].get("properties", {}).get("fontSize")), 27)
        lpt = num(lit(o.get("label", [{}])[0].get("properties", {}).get("fontSize")), 12)
        avail = p["width"] - pl - pr_ - 2 * ipad
        for pj_ in vis.get("query", {}).get("queryState", {}).get("Data", {}).get("projections", []):
            m = pj_["field"].get("Measure", {}).get("Property", "")
            cands, kind = measure_candidates(m, ev, fmts.get(m))
            worst = max(cands, key=lambda s: width(s, vpt, True))
            need = width(worst, vpt, True)
            add(f"card value [{m}] {vpt:g}pt (single line, {kind}, {len(cands)} states)", worst, need, avail, "px", need <= avail)
            lab = pj_.get("displayName") or m
            fixed = pt_ + pb + 2 * ipad + vpt * PX_PER_PT * 1.25
            lh = lpt * PX_PER_PT * 1.3
            lines_av = max(0, int((p["height"] - fixed) // lh))
            lines = wrap_lines(lab, lpt, True, avail)
            add(f"card label {lpt:g}pt (wraps)", lab, lines, lines_av, "lines", lines <= lines_av,
                grow=(fixed + lines * lh - p["height"]) if lines != math.inf else 0)
    elif vt == "slicer":
        o = vis.get("objects", {})
        hd = o.get("header", [{}])[0].get("properties", {})
        txt = (lit(hd.get("text"), "''") or "").strip("'")
        avail_h = p["width"] - pl - pr_ - 8
        need = width(txt, 12, True)
        add("slicer header (theme header 12pt semibold, single line)", txt, need, avail_h, "px", need <= avail_h)
        b = vis.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [{}])[0].get("field", {})
        prop = b.get("Column", {}).get("Property", "")
        vals = ev.get(SLICER_FIELD.get(prop, ""), []) + ["Multiple selections", "All"]
        worst = max(vals, key=lambda s: width(s, 10, False))
        avail_i = p["width"] - pl - pr_ - 8 - 24
        need = width(worst, 10, False)
        add(f"slicer dropdown value [{prop}] 10pt", worst, need, avail_i, "px", need <= avail_i)
    elif vt == "textbox":
        paras = vis.get("objects", {}).get("general", [{}])[0].get("properties", {}).get("paragraphs", [])
        avail = p["width"] - pl - pr_ - 4
        hneed = 0
        for para in paras:
            runs = para.get("textRuns", [])
            if not runs:
                hneed += 10 * PX_PER_PT * 1.3
                continue
            t = "".join(r.get("value", "") for r in runs)
            ptx = max(num(str(r.get("textStyle", {}).get("fontSize", "10pt")).replace("pt", ""), 10) for r in runs)
            bold = any(str(r.get("textStyle", {}).get("fontWeight", "")).lower() == "bold" for r in runs)
            ln = wrap_lines(t, ptx, bold, avail)
            hneed += (ln if ln != math.inf else 99) * ptx * PX_PER_PT * 1.3
        txt = " / ".join("".join(r.get("value", "") for r in pa.get("textRuns", [])) for pa in paras)
        hav = p["height"] - pt_ - pb
        add("textbox (word wrap, height)", txt, hneed, hav, "px", hneed <= hav, grow=hneed - hav)
    elif vt == "tableEx":
        pr = vis.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [])
        if len(pr) == 1 and "Measure" in pr[0]["field"]:
            m = pr[0]["field"]["Measure"]["Property"]
            cands, kind = measure_candidates(m, ev, fmts.get(m))
            if kind == "text":
                o = vis.get("objects", {})
                vpt = num(lit(o.get("values", [{}])[0].get("properties", {}).get("fontSize")), 10)
                hpt = num(lit(o.get("columnHeaders", [{}])[0].get("properties", {}).get("fontSize")), 10)
                avail = p["width"] - pl - pr_ - 2 * 8 - 16
                worst = max(cands, key=lambda s: wrap_lines(s, vpt, False, avail))
                ln = wrap_lines(worst, vpt, False, avail)
                hl = wrap_lines(pr[0].get("displayName") or m, hpt, True, avail)
                need = pt_ + pb + hl * hpt * PX_PER_PT * 1.3 + 8 + ln * vpt * PX_PER_PT * 1.3 + 8
                hav = p["height"]
                add(f"single-measure table cell [{m}] {vpt:g}pt (word wrap, {len(cands)} states)", worst, need, hav, "px",
                    need <= hav, grow=need - hav)
    if vco.get("title") and vt not in ("textbox", "slicer", "cardVisual"):
        tp = vco["title"][0]["properties"]
        if (lit(tp.get("show"), "true") or "true") != "false":
            tt = (lit(tp.get("text"), "''") or "").strip("'")
            tpt = num(lit(tp.get("fontSize")), 12)
            if tt:
                ln = wrap_lines(tt, tpt, (lit(tp.get("bold")) or "") == "true", p["width"] - pl - pr_ - 8)
                add(f"title {tpt:g}pt (titleWrap, max 2 lines)", tt, ln, 2, "lines", ln <= 2)
    if vt in BAR_TYPES:
        for pj_ in vis.get("query", {}).get("queryState", {}).get("Category", {}).get("projections", []):
            prop = pj_["field"].get("Column", {}).get("Property", "")
            key = AXIS_FIELD.get(prop)
            if key:
                o = vis.get("objects", {})
                apt = num(lit(o.get("categoryAxis", [{}])[0].get("properties", {}).get("fontSize")), 9)
                worst = max(ev[key], key=lambda s: width(s, apt, False))
                need, avail = width(worst, apt, False), p["width"] * BAR_AXIS_SHARE
                add(f"bar category axis [{prop}] {apt:g}pt", worst, need, avail, "px", need <= avail,
                    "model: category labels limited to about 30% of the chart width before truncation")
    return items


def audit(root, data_root):
    ctx = context(root, data_root)
    ev = ctx["ev"]
    P = glob.glob(os.path.join(root, "*.Report", "definition", "pages"))[0]
    pages = {}
    for page in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
        pj = json.load(open(os.path.join(P, page, "page.json")))
        items = []
        for f in sorted(glob.glob(os.path.join(P, page, "visuals", "*", "visual.json"))):
            items += check_visual(json.load(open(f)), ctx)
        pages[page] = {"displayName": pj["displayName"], "items": items, "fail": sum(1 for i in items if i["status"] == "FAIL"),
                       "checked": len(items)}
    return {"method": __doc__.strip().split("\n\n")[0], "safety_factor": SAFETY, "font_proxy": "Liberation Sans (Arial metrics)",
            "bar_axis_share": BAR_AXIS_SHARE,
            "entity_value_counts": {k: len(v) for k, v in ev.items()},
            "longest": {k: max(v, key=len) if v else "" for k, v in ev.items()}, "pages": pages,
            "fail_total": sum(p["fail"] for p in pages.values()), "checked_total": sum(p["checked"] for p in pages.values())}


if __name__ == "__main__":
    r = audit(sys.argv[1], sys.argv[2])
    json.dump(r, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
    for pid, p in r["pages"].items():
        print(f"{p['displayName'][:36]:<36} checked {p['checked']:>3}  FAIL {p['fail']}")
        for i in p["items"]:
            if i["status"] == "FAIL":
                print(f"   {i['visual'][-6:]} {i['element'][:70]:<70} need {i['need']} / {i['available']} {i['unit']} | {i['worst_text'][:50]}")
    print("TOTAL checked", r["checked_total"], "FAIL", r["fail_total"])
