"""Out-of-bounds and overlap detection for every page (overlaps on the header band are by design)."""
import json, glob, os, sys
root, out = sys.argv[1], sys.argv[2]
P = glob.glob(os.path.join(root, "*.Report/definition/pages"))[0]
res = {}
for page in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
    pj = json.load(open(os.path.join(P, page, "page.json")))
    R = [(v["name"], v["position"], v["visual"].get("visualType")) for v in
         (json.load(open(f)) for f in glob.glob(os.path.join(P, page, "visuals/*/visual.json")))]
    oob, ov = [], []
    for i, (a, p, ta) in enumerate(R):
        if p["x"] + p["width"] > pj["width"] + 0.5 or p["y"] + p["height"] > pj["height"] + 0.5: oob.append(a)
        for (c, q, tc) in R[i + 1:]:
            ix = min(p["x"] + p["width"], q["x"] + q["width"]) - max(p["x"], q["x"])
            iy = min(p["y"] + p["height"], q["y"] + q["height"]) - max(p["y"], q["y"])
            if ix > 0.5 and iy > 0.5:
                header = min(p["y"], q["y"]) < 72 and "textbox" in (ta, tc)
                ov.append({"a": a, "b": c, "by_design_header_band": header})
    names = {n for n, _, _ in R}
    bad_inter = [i for i in pj.get("visualInteractions", []) if i["source"] not in names or i["target"] not in names]
    # Clipping heuristics (Segoe UI average glyph width ~0.55 x font size px at 96 dpi; pt -> px x1.333)
    clip = []
    for f in glob.glob(os.path.join(P, page, "visuals/*/visual.json")):
        v = json.load(open(f)); pos = v["position"]; vt = v["visual"].get("visualType")
        t = v["visual"].get("visualContainerObjects", {}).get("title")
        if t and "text" in t[0]["properties"]:
            txt = t[0]["properties"]["text"]["expr"]["Literal"]["Value"].strip("'")
            fs = float(t[0]["properties"].get("fontSize", {}).get("expr", {}).get("Literal", {}).get("Value", "11D").rstrip("D"))
            need = len(txt) * fs * 1.333 * 0.55
            if need > (pos["width"] - 16) * 2: clip.append({"visual": v["name"], "kind": "title", "chars": len(txt), "width": pos["width"]})
        if vt == "cardVisual":
            for pr in v["visual"]["query"]["queryState"]["Data"]["projections"]:
                lab = pr.get("displayName", ""); lp = v["visual"]["objects"]["label"][0]["properties"]
                fs = float(lp.get("fontSize", {}).get("expr", {}).get("Literal", {}).get("Value", "9D").rstrip("D"))
                need = len(lab) * fs * 1.333 * 0.55
                if need > (pos["width"] - 16) * 2: clip.append({"visual": v["name"], "kind": "card label", "chars": len(lab), "width": pos["width"]})
        if vt == "textbox":
            for para in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]:
                need = sum(len(r["value"]) * float(r["textStyle"]["fontSize"].rstrip("pt")) * 1.333 * 0.55 for r in para["textRuns"])
                lines = max(1, int((pos["height"] - 4) // 15))
                if need > (pos["width"] - 12) * lines * max(1, len(v["visual"]["objects"]["general"][0]["properties"]["paragraphs"])) / len(v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]) * 1.0:
                    clip.append({"visual": v["name"], "kind": "textbox overflow", "need_px": int(need), "width": pos["width"], "height": pos["height"]})
    res[pj["displayName"]] = {"visuals": len(R), "out_of_bounds": oob, "broken_interactions": bad_inter, "clipping_risks": clip,
                              "unexpected_overlaps": [o for o in ov if not o["by_design_header_band"]],
                              "header_band_overlaps": len([o for o in ov if o["by_design_header_band"]])}
json.dump(res, open(out, "w"), indent=2)
print(json.dumps({k: (v["visuals"], len(v["out_of_bounds"]), len(v["unexpected_overlaps"]), len(v["broken_interactions"]), len(v["clipping_risks"])) for k, v in res.items()}))
for k, v in res.items():
    for c in v["clipping_risks"]: print("  CLIP?", k, c)
