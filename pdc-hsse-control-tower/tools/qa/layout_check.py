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
    res[pj["displayName"]] = {"visuals": len(R), "out_of_bounds": oob,
                              "unexpected_overlaps": [o for o in ov if not o["by_design_header_band"]],
                              "header_band_overlaps": len([o for o in ov if o["by_design_header_band"]])}
json.dump(res, open(out, "w"), indent=2)
print(json.dumps({k: (v["visuals"], len(v["out_of_bounds"]), len(v["unexpected_overlaps"])) for k, v in res.items()}))
