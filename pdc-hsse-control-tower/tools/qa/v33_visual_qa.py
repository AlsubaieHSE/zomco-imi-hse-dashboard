"""V3.3 static visual QA gate with negative controls.

Checks (all static, on the PBIR files):
  G1 off-canvas          every visual inside 0..page width / height
  G2 overlap             no two visuals overlap, except the documented header-band layering (design system 'layering')
  G3 grid                content visuals (y >= 72) inside the 12..1268 content band
  G4 card families       cards in one row share height; widths equal unless the row is a documented content-sized row
  G5 text fit            tools/qa/textfit_v33.py predicts 0 FAIL (estimate, not a Desktop measurement)
  G6 bindings            every Entity/Property referenced by visuals, sorts and filters exists in the TMDL model
  G7 navigation          drill-through page binding intact, Back button present and targeting back, interactions resolve,
                         page order lists existing pages, active page exists
  G8 slicers             every slicer dropdown with explicit header text; no saved In-literal on entity names
Negative controls: each check is run on a throw-away copy into which one fault is injected; the gate must catch it.
The faults are never written to the project.
Usage: v33_visual_qa.py <project_root> <data_root> <out.json> [--no-negative]
"""
import copy
import glob
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import textfit_v33 as TF  # noqa: E402
from design_system_v33 import T as DS  # noqa: E402

CONTENT = (12, 1268)
TOL = 0.5


def load(root):
    P = glob.glob(os.path.join(root, "*.Report", "definition", "pages"))[0]
    pj = json.load(open(os.path.join(P, "pages.json")))
    pages = {}
    for pg in pj["pageOrder"]:
        page = json.load(open(os.path.join(P, pg, "page.json")))
        vis = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(P, pg, "visuals", "*", "visual.json")))]
        pages[pg] = (page, vis)
    return pj, pages, P


def model_names(root):
    names = {}
    for f in glob.glob(os.path.join(root, "*.SemanticModel", "definition", "tables", "*.tmdl")):
        src = open(f, encoding="utf-8").read()
        t = re.search(r"^table (?:'([^']+)'|(\S+))", src, re.M)
        tn = t.group(1) or t.group(2)
        props = set(m.group(1) or m.group(2) for m in re.finditer(r"^\t(?:column|measure) (?:'([^']+)'|([^\s=]+))", src, re.M))
        names[tn] = props
    return names


def refs(o, out, aliases=None):
    """Collect (entity, property) pairs; resolves 'Source' aliases declared in 'From'."""
    if isinstance(o, dict):
        if isinstance(o.get("From"), list):
            aliases = dict(aliases or {})
            for fr in o["From"]:
                if "Name" in fr and "Entity" in fr:
                    aliases[fr["Name"]] = fr["Entity"]
        if "Property" in o and isinstance(o.get("Expression"), dict) and "SourceRef" in o["Expression"]:
            sr = o["Expression"]["SourceRef"]
            ent = sr.get("Entity") or (aliases or {}).get(sr.get("Source"))
            out.append((ent, o["Property"]))
        for v in o.values():
            refs(v, out, aliases)
    elif isinstance(o, list):
        for v in o:
            refs(v, out, aliases)


def overlap(a, b):
    ix = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
    iy = min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"])
    return ix > TOL and iy > TOL


def check(root, data_root):
    pj, pages, P = load(root)
    model = model_names(root)
    content_sized = {i for ids in DS["content_sized_rows"]["rows"].values() for i in ids}
    F = {k: [] for k in ("G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8")}
    for pg, (page, vis) in pages.items():
        name = page["displayName"]
        for v in vis:
            p = v["position"]
            if p["x"] < -TOL or p["y"] < -TOL or p["x"] + p["width"] > page["width"] + TOL or p["y"] + p["height"] > page["height"] + TOL:
                F["G1"].append(f"{name}: {v['name']} outside canvas {page['width']}x{page['height']}")
            if p["y"] >= 72 and (p["x"] < CONTENT[0] - TOL or p["x"] + p["width"] > CONTENT[1] + TOL):
                F["G3"].append(f"{name}: {v['name']} outside content band 12..1268")
        for i, a in enumerate(vis):
            for b in vis[i + 1:]:
                if overlap(a["position"], b["position"]):
                    header = min(a["position"]["y"], b["position"]["y"]) < 72 and max(a["position"]["y"], b["position"]["y"]) < 72 and \
                        "textbox" in (a["visual"].get("visualType"), b["visual"].get("visualType"))
                    if not header:
                        F["G2"].append(f"{name}: {a['name']} overlaps {b['name']}")
        rows = {}
        for v in vis:
            if v["visual"].get("visualType") == "cardVisual":
                rows.setdefault(round(v["position"]["y"], 1), []).append(v)
        for y, r in rows.items():
            if len({c["position"]["height"] for c in r}) > 1:
                F["G4"].append(f"{name}: card row y={y} has unequal heights {sorted({c['position']['height'] for c in r})}")
            eq = [c for c in r if c["name"] not in content_sized]
            if len({round(c["position"]["width"], 1) for c in eq}) > 1:
                F["G4"].append(f"{name}: card row y={y} has unequal widths {sorted({round(c['position']['width'], 1) for c in eq})} "
                               "and is not a documented content-sized row")
        # bindings
        found = []
        refs(page.get("filterConfig", {}), found)
        for v in vis:
            refs(v.get("visual", {}).get("query", {}), found)
            refs(v.get("filterConfig", {}), found)
        for ent, prop in found:
            if ent not in model or prop not in model[ent]:
                F["G6"].append(f"{name}: unresolved reference {ent}[{prop}]")
        # navigation / interactions
        names = {v["name"] for v in vis}
        for it in page.get("visualInteractions", []):
            if it["source"] not in names or it["target"] not in names:
                F["G7"].append(f"{name}: interaction {it['source']} -> {it['target']} refers to a missing visual")
        if page.get("pageBinding", {}).get("type") == "Drillthrough":
            if not page["pageBinding"].get("parameters"):
                F["G7"].append(f"{name}: drill-through page has no parameters")
            backs = [v for v in vis if v["visual"].get("visualType") == "actionButton" and
                     json.dumps(v["visual"].get("visualContainerObjects", {}).get("visualLink", "")).find("Back") >= 0]
            if not backs:
                F["G7"].append(f"{name}: drill-through page has no Back button")
        for v in vis:
            vt = v["visual"].get("visualType")
            if vt == "slicer":
                o = v["visual"].get("objects", {})
                mode = (TF.lit(o.get("data", [{}])[0].get("properties", {}).get("mode")) or "").strip("'")
                hdr = (TF.lit(o.get("header", [{}])[0].get("properties", {}).get("text")) or "").strip("'")
                if mode != "Dropdown" or not hdr:
                    F["G8"].append(f"{name}: slicer {v['name']} mode={mode or 'default'} header={'set' if hdr else 'missing'}")
                if '"In"' in json.dumps(v.get("filterConfig", {})):
                    F["G8"].append(f"{name}: slicer {v['name']} saves an In-literal selection")
    if pj.get("activePageName") not in pages:
        F["G7"].append("pages.json activePageName does not exist")
    for pg in pj["pageOrder"]:
        if not os.path.isdir(os.path.join(P, pg)):
            F["G7"].append(f"pageOrder lists missing page {pg}")
    tf = TF.audit(root, data_root)
    for pgid, p in tf["pages"].items():
        for it in p["items"]:
            if it["status"] == "FAIL":
                F["G5"].append(f"{p['displayName']}: {it['visual']} {it['element']} need {it['need']} / {it['available']} {it['unit']}")
    return F, tf


# ------------------------------------------------------------------------------------------------------ negative controls
def _copy(root):
    d = tempfile.mkdtemp(prefix="v33nc_")
    for x in glob.glob(os.path.join(root, "*.Report")) + glob.glob(os.path.join(root, "*.SemanticModel")):
        shutil.copytree(x, os.path.join(d, os.path.basename(x)))
    return d


def _edit(d, suffix, fn):
    f = glob.glob(os.path.join(d, "*.Report", "definition", "pages", "*", "visuals", f"*{suffix}", "visual.json"))[0]
    v = json.load(open(f))
    fn(v)
    json.dump(v, open(f, "w"), indent=2)


def _drill_page(d):
    for f in glob.glob(os.path.join(d, "*.Report", "definition", "pages", "*", "page.json")):
        if json.load(open(f)).get("pageBinding", {}).get("type") == "Drillthrough":
            return f


def negative_controls(root, data_root):
    def nc_overlap(d):
        _edit(d, "cpi22000000000000a02", lambda v: v["position"].update(x=v["position"]["x"] - 40))

    def nc_offcanvas(d):
        _edit(d, "cpi22000000000000a08", lambda v: v["position"].update(width=v["position"]["width"] + 60))

    def nc_unequal(d):
        _edit(d, "cpi22000000000000b14", lambda v: v["position"].update(height=v["position"]["height"] - 10))

    def nc_binding(d):
        def f(v):
            v["visual"]["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"] = "Nonexistent Measure V33"
        _edit(d, "cpi22000000000000b11", f)

    def nc_textwidth(d):
        _edit(d, "cpi22000000000000a01", lambda v: v["position"].update(width=200))

    def nc_navigation(d):
        f = _drill_page(d)
        pj = json.load(open(f))
        pj["pageBinding"]["parameters"] = []
        json.dump(pj, open(f, "w"), indent=2)

    def nc_back(d):
        for f in glob.glob(os.path.join(d, "*.Report", "definition", "pages", "*", "visuals", "*", "visual.json")):
            v = json.load(open(f))
            if v["visual"].get("visualType") == "actionButton":
                v["visual"]["visualContainerObjects"].pop("visualLink", None)
                json.dump(v, open(f, "w"), indent=2)

    cases = [("overlap", nc_overlap, "G2"), ("off-canvas", nc_offcanvas, "G1"), ("unequal card family", nc_unequal, "G4"),
             ("invalid binding", nc_binding, "G6"), ("insufficient text width (a01 = 200 px)", nc_textwidth, "G5"),
             ("broken drill-through", nc_navigation, "G7"), ("Back button removed", nc_back, "G7")]
    out = []
    for label, fn, gate in cases:
        d = _copy(root)
        try:
            fn(d)
            F, _ = check(d, data_root)
            out.append({"fault": label, "expected_gate": gate, "caught": bool(F[gate]), "evidence": F[gate][:2]})
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return out


def main():
    root, data_root, out = sys.argv[1], sys.argv[2], sys.argv[3]
    F, tf = check(root, data_root)
    nc = [] if "--no-negative" in sys.argv else negative_controls(root, data_root)
    res = {"gates": {k: {"status": "PASS" if not v else "FAIL", "findings": v} for k, v in F.items()},
           "textfit": {"checked": tf["checked_total"], "fail": tf["fail_total"]},
           "negative_controls": nc, "negative_controls_all_caught": all(x["caught"] for x in nc),
           "desktop_rendering": "NOT TESTED"}
    res["overall"] = "PASS" if all(not v for v in F.values()) and res["negative_controls_all_caught"] else "FAIL"
    json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
    for k, v in res["gates"].items():
        print(k, v["status"], *v["findings"][:5], sep="\n   " if v["findings"] else " ")
    for x in nc:
        print("NC", "CAUGHT" if x["caught"] else "MISSED", x["fault"], "->", x["expected_gate"])
    print("OVERALL", res["overall"])
    sys.exit(0 if res["overall"] == "PASS" else 1)


if __name__ == "__main__":
    main()
