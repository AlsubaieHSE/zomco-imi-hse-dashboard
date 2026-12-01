"""Static regression check: baseline (v2.1) PBIP vs current PBIP.
Proves existing measures/relationships/pages/visuals are preserved, and lists every difference."""
import json, re, os, sys, glob
base, new, out = sys.argv[1], sys.argv[2], sys.argv[3]
def sm(r): return glob.glob(os.path.join(r, "*.SemanticModel"))[0]
def measures(r):
    txt = open(os.path.join(sm(r), "definition/tables/Measure.tmdl"), encoding="utf-8").read()
    res = {}
    for m in re.finditer(r"\tmeasure ('(?:[^']|'')+'|\S+) =(.*?)(?=\n\t(?:///|measure |column |partition )|\Z)", txt, re.S):
        body = re.sub(r"\n\t\t(displayFolder|lineageTag|formatString):.*", "", m.group(2)).strip()
        fmt = re.search(r"formatString: (.*)", m.group(2))
        res[m.group(1).strip("'")] = (body, fmt.group(1).strip() if fmt else None)
    return res
def rels(r):
    t = open(os.path.join(sm(r), "definition/relationships.tmdl"), encoding="utf-8").read()
    return {(re.search(r"fromColumn: (.*)", b).group(1).strip(), re.search(r"toColumn: (.*)", b).group(1).strip(), "crossFilteringBehavior" in b)
            for b in t.split("relationship ")[1:]}
R = {"measures": {}, "relationships": {}, "tables": {}, "pages": {}, "visuals": {}}
bm, nm = measures(base), measures(new)
R["measures"] = {"baseline": len(bm), "current": len(nm),
                 "removed": sorted(set(bm) - set(nm)),
                 "expression_changed": sorted(k for k in bm if k in nm and bm[k][0] != nm[k][0]),
                 "format_changed": sorted(k for k in bm if k in nm and bm[k][1] != nm[k][1]),
                 "added": len(set(nm) - set(bm))}
br, nr = rels(base), rels(new)
R["relationships"] = {"baseline": len(br), "current": len(nr), "removed": sorted(map(str, br - nr)),
                      "added": sorted(map(str, nr - br)), "bidirectional_current": sorted(str(x) for x in nr if x[2])}
bt = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(sm(base), "definition/tables/*.tmdl"))}
nt = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(sm(new), "definition/tables/*.tmdl"))}
R["tables"] = {"removed": sorted(set(bt) - set(nt)), "added": sorted(set(nt) - set(bt)),
               "modified": sorted(k for k in bt if k in nt and bt[k] != nt[k])}
for k in R["tables"]["modified"]:
    bc = set(re.findall(r"\n\tcolumn ('(?:[^']|'')+'|\S+)", bt[k])); nc = set(re.findall(r"\n\tcolumn ('(?:[^']|'')+'|\S+)", nt[k]))
    R["tables"].setdefault("columns_removed", {})[k] = sorted(bc - nc)
def pages(r):
    d = glob.glob(os.path.join(r, "*.Report/definition/pages"))[0]
    order = json.load(open(os.path.join(d, "pages.json")))["pageOrder"]
    return d, order, {p: json.load(open(os.path.join(d, p, "page.json")))["displayName"] for p in order}
bd, bo, bp = pages(base); nd, no, np_ = pages(new)
R["pages"] = {"order_preserved": bo == no, "removed": sorted(set(bp) - set(np_)),
              "renamed": {p: [bp[p], np_[p]] for p in bp if p in np_ and bp[p] != np_[p]},
              "page_json_changed": sorted(np_[p] for p in bp if p in np_ and
                   json.load(open(os.path.join(bd, p, "page.json"))) != json.load(open(os.path.join(nd, p, "page.json"))))}
vis = {"removed": [], "changed": [], "added": 0, "unchanged": 0}
for p in bp:
    bv = {os.path.basename(os.path.dirname(f)): json.load(open(f)) for f in glob.glob(os.path.join(bd, p, "visuals/*/visual.json"))}
    nv = {os.path.basename(os.path.dirname(f)): json.load(open(f)) for f in glob.glob(os.path.join(nd, p, "visuals/*/visual.json"))}
    for k in bv:
        if k not in nv: vis["removed"].append(f"{bp[p]}/{k}")
        elif bv[k] != nv[k]: vis["changed"].append(f"{bp[p]}/{k}")
        else: vis["unchanged"] += 1
    vis["added"] += len(set(nv) - set(bv))
R["visuals"] = vis
json.dump(R, open(out, "w"), indent=2)
print(json.dumps(R, indent=1))
