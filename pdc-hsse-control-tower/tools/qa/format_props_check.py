"""Check every (visualType, object, property) emitted in visual.json against
(1) the Microsoft base theme's visualStyles catalogue and (2) usage in the baseline report."""
import json, glob, os, sys
new_root, base_root = sys.argv[1], sys.argv[2]
theme = json.load(open(glob.glob(os.path.join(new_root, "**/BaseThemes/*.json"), recursive=True)[0]))
vs = theme["visualStyles"]
def theme_has(vt, obj, prop):
    for t in (vt, "*"):
        for _, objs in vs.get(t, {}).items():
            for o in objs.get(obj, []) if isinstance(objs.get(obj), list) else []:
                if prop in o: return True
    return False
def usage(root):
    u = set()
    for f in glob.glob(os.path.join(root, "**/visuals/*/visual.json"), recursive=True):
        v = json.load(open(f)); vt = v["visual"].get("visualType")
        for sect in ("objects", "visualContainerObjects"):
            for obj, arr in v["visual"].get(sect, {}).items():
                for e in arr:
                    for p in e.get("properties", {}): u.add((vt, sect, obj, p))
    return u
base = usage(base_root); new = usage(new_root)
# visualContainerObjects are validated strictly (additionalProperties:false) by the PBIR visualConfiguration schema,
# so a schema PASS confirms them. Formatting objects are confirmed if the same object.property is already used in the
# baseline by a visual of the same family (cartesian charts / table-matrix share their formatting object model).
FAMILY = {"charts": {"clusteredBarChart", "hundredPercentStackedBarChart", "lineChart", "barChart", "scatterChart", "clusteredColumnChart"},
          "tables": {"tableEx", "pivotTable"}}
def fam(vt): return next((k for k, v in FAMILY.items() if vt in v), vt)
base_fam = {(fam(vt), sect, obj, p) for (vt, sect, obj, p) in base}
unknown = []
for (vt, sect, obj, p) in sorted(new - base):
    if sect == "visualContainerObjects": continue
    if (fam(vt), sect, obj, p) in base_fam: continue
    if not theme_has(vt, obj, p):
        unknown.append((vt, sect, obj, p))
print("new property combos vs baseline:", len(new - base))
for x in sorted(new - base): print("  ", x, "confirmed" if x not in unknown else "NOT CONFIRMED")
print("UNCONFIRMED:", len(unknown))
