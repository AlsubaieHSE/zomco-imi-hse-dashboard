"""V3.3 visual inventory and fingerprints of a PBIP report (static).

Per visual: page, id, type, business purpose (derived from title / measure / text), position, size, z, tab order, field
bindings, formatting fingerprint, container padding, text-fit requirement class.
Fingerprints (separate, per the V3.3 brief): report geometry, visual formatting, functional bindings (query, filters,
interactions, drill-through, bookmarks, navigation).

Usage: v33_inventory.py <project_root> <out.json>      (importable: inventory(root) -> dict)
"""
import glob
import hashlib
import json
import os
import sys


def _h(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def lit(o, default=None):
    try:
        return o["expr"]["Literal"]["Value"]
    except Exception:
        return default


def bindings(v):
    out = []
    qs = v.get("visual", {}).get("query", {}).get("queryState", {})
    for role, r in qs.items():
        for p in r.get("projections", []):
            f = p.get("field", {})
            for kind in ("Measure", "Column", "Aggregation", "HierarchyLevel"):
                if kind in f:
                    x = f[kind]
                    if kind == "Aggregation":
                        x = x["Expression"].get("Column", x["Expression"])
                    ent = x.get("Expression", {}).get("SourceRef", {}).get("Entity", "?")
                    out.append({"role": role, "kind": kind, "entity": ent, "property": x.get("Property", "?"),
                                "displayName": p.get("displayName")})
    return out


def texts(v):
    vis = v.get("visual", {})
    if vis.get("visualType") == "textbox":
        try:
            paras = vis["objects"]["general"][0]["properties"]["paragraphs"]
            return " / ".join("".join(r.get("value", "") for r in p.get("textRuns", [])) for p in paras)
        except Exception:
            return ""
    t = vis.get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {}).get("text")
    return (lit(t, "") or "").strip("'")


def purpose(v):
    vt = v.get("visual", {}).get("visualType", "?")
    tx = texts(v)
    b = bindings(v)
    if vt == "textbox":
        return ("Header / context text: " if v["position"]["y"] < 72 else "Section label or note: ") + tx[:80]
    if vt == "slicer":
        return "Filter: " + ", ".join(x["property"] for x in b)
    if vt == "cardVisual":
        return "KPI card: " + ", ".join((x["displayName"] or x["property"]) for x in b)
    if vt in ("actionButton", "pageNavigator", "bookmarkNavigator"):
        return "Navigation: " + vt
    return f"{vt}: " + (tx or ", ".join(x["property"] for x in b)[:80])


def textfit_class(v):
    vt = v.get("visual", {}).get("visualType", "?")
    if vt == "cardVisual":
        return "card value single line + label wrap"
    if vt == "slicer":
        return "slicer header single line + dropdown item"
    if vt == "textbox":
        return "wrapping text in fixed box"
    if vt in ("tableEx", "pivotTable"):
        return "column headers / wrapped cells"
    if vt in ("barChart", "clusteredBarChart", "columnChart", "clusteredColumnChart", "lineChart", "lineClusteredColumnComboChart"):
        return "title wrap + category axis labels"
    return "title wrap"


def formatting(v):
    vis = v.get("visual", {})
    return {"objects": vis.get("objects", {}), "visualContainerObjects": vis.get("visualContainerObjects", {})}


def functional(v):
    vis = v.get("visual", {})
    return {"query": vis.get("query", {}), "filters": v.get("filterConfig", {}), "drillFilterOtherVisuals": vis.get("drillFilterOtherVisuals"),
            "visualType": vis.get("visualType"), "isHidden": v.get("isHidden", False),
            "link": vis.get("visualContainerObjects", {}).get("visualLink"), "howCreated": v.get("howCreated")}


def inventory(root):
    P = glob.glob(os.path.join(root, "*.Report", "definition", "pages"))[0]
    order = json.load(open(os.path.join(P, "pages.json")))
    pages, visuals = [], []
    geo_fp, fmt_fp, fun_fp = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    for page in order["pageOrder"]:
        pj = json.load(open(os.path.join(P, page, "page.json")))
        pg = {"id": page, "displayName": pj["displayName"], "width": pj["width"], "height": pj["height"],
              "displayOption": pj.get("displayOption"), "visibility": pj.get("visibility", "AlwaysVisible"),
              "pageType": pj.get("pageBinding", {}).get("type"), "interactions": len(pj.get("visualInteractions", [])),
              "filters_sha256": _h(pj.get("filterConfig", {})), "binding_sha256": _h(pj.get("pageBinding", {}))}
        geo_fp.update(_h({k: pj[k] for k in ("width", "height", "displayOption")}).encode())
        fmt_fp.update(_h(pj.get("objects", {})).encode())
        fun_fp.update(_h({"filters": pj.get("filterConfig"), "binding": pj.get("pageBinding"), "inter": pj.get("visualInteractions"),
                          "vis": pj.get("visibility")}).encode())
        n = 0
        for f in sorted(glob.glob(os.path.join(P, page, "visuals", "*", "visual.json"))):
            v = json.load(open(f))
            p = v["position"]
            vco = v.get("visual", {}).get("visualContainerObjects", {})
            pad = vco.get("padding", [{}])[0].get("properties", {})
            rec = {"page": pj["displayName"], "page_id": page, "id": v["name"], "type": v.get("visual", {}).get("visualType", v.get("visualGroup") and "group"),
                   "purpose": purpose(v), "x": p["x"], "y": p["y"], "width": p["width"], "height": p["height"],
                   "z": p.get("z"), "tabOrder": p.get("tabOrder"), "text": texts(v)[:200], "bindings": bindings(v),
                   "padding": {k: lit(x) for k, x in pad.items()}, "text_fit": textfit_class(v),
                   "formatting_sha256": _h(formatting(v)), "functional_sha256": _h(functional(v)), "hidden": v.get("isHidden", False)}
            visuals.append(rec)
            geo_fp.update(_h([v["name"], p]).encode())
            fmt_fp.update(_h([v["name"], formatting(v)]).encode())
            fun_fp.update(_h([v["name"], functional(v)]).encode())
            n += 1
        pg["visuals"] = n
        pages.append(pg)
    bm = sorted(glob.glob(os.path.join(root, "*.Report", "definition", "bookmarks", "*.json")))
    fun_fp.update(_h([json.load(open(b)) for b in bm]).encode())
    rep = os.path.join(glob.glob(os.path.join(root, "*.Report", "definition"))[0], "report.json")
    rj = json.load(open(rep))
    fun_fp.update(_h(rj.get("filterConfig", {})).encode())
    return {"pages": pages, "visuals": visuals, "page_order": order["pageOrder"], "active_page": order.get("activePageName"),
            "bookmarks": len(bm), "visual_count": len(visuals),
            "fingerprints": {"report_geometry": geo_fp.hexdigest(), "visual_formatting": fmt_fp.hexdigest(),
                             "functional_bindings": fun_fp.hexdigest()}}


if __name__ == "__main__":
    inv = inventory(sys.argv[1])
    json.dump(inv, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"visual_count": inv["visual_count"], "pages": [(p["displayName"], p["visuals"], f"{p['width']}x{p['height']}")
                                                                    for p in inv["pages"]], **inv["fingerprints"]}, indent=1))
