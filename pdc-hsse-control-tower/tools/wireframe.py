"""Render a layout WIREFRAME of a PBIR page from visual.json coordinates.
This is NOT a Power BI render: it shows position, type and bound fields only."""
import json, glob, os, sys, html
root, page, out = sys.argv[1], sys.argv[2], sys.argv[3]
P = os.path.join(root, "PDC_KPI_Dashboard.Report/definition/pages", page)
pj = json.load(open(os.path.join(P, "page.json")))
col = {"cardVisual": "#EEF4FA", "tableEx": "#FFFFFF", "slicer": "#FDF6E3", "lineChart": "#F3F0FA", "textbox": "#F7F8FA", "actionButton": "#FDECEC"}
def label(v):
    vt = v["visual"].get("visualType")
    if vt == "textbox":
        return " ".join(r["value"] for p in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"] for r in p["textRuns"])
    q = v["visual"].get("query", {}).get("queryState", {})
    names = [p.get("displayName") or p["queryRef"] for k in q for p in q[k]["projections"]]
    t = v["visual"].get("visualContainerObjects", {}).get("title")
    tt = t[0]["properties"].get("text", {}).get("expr", {}).get("Literal", {}).get("Value", "").strip("'") if t else ""
    return (tt + " | " if tt else "") + ", ".join(names)
boxes = []
for f in glob.glob(os.path.join(P, "visuals/*/visual.json")):
    v = json.load(open(f)); p = v["position"]; vt = v["visual"].get("visualType")
    boxes.append((p.get("z", 0), f'<div class="b" style="left:{p["x"]}px;top:{p["y"]}px;width:{p["width"]}px;height:{p["height"]}px;'
                 f'background:{col.get(vt,"#fff")};z-index:{int(p.get("z",0))}"><b>{vt}</b> {html.escape(label(v))}</div>'))
doc = f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;font:10px/1.25 Segoe UI,Arial,sans-serif;color:#344054;background:#e9edf2}}
.pg{{position:relative;width:{pj['width']}px;height:{pj['height']}px;background:#f4f7fb;margin:0}}
.b{{position:absolute;box-sizing:border-box;border:1px solid #9fb3c8;border-radius:6px;padding:3px 5px;overflow:hidden}}
.b b{{color:#0B3A5B;font-size:9px;text-transform:uppercase;margin-right:4px}}
.cap{{position:absolute;right:8px;bottom:4px;color:#98A2B3;font-size:11px}}</style>
<div class="pg">{''.join(b for _, b in sorted(boxes))}<div class="cap">WIREFRAME from PBIR coordinates - not a Power BI render</div></div>"""
open(out, "w").write(doc)
