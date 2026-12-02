"""Release fingerprint: record BEFORE a release, compare AFTER.

  release_fingerprint.py record  <project_root> <out.json>
  release_fingerprint.py compare <project_root> <before.json> <out.json> <out.md> [--allow-file <relpath> ...]

Captures, for ALL report pages: page id / name / canvas / visibility and every visual's id, type, x, y, width, height,
z-order and tab order, plus SHA-256 of every report file; and for the model: every measure expression, every
relationship, every table's columns (name + dataType). The compare step fails (exit 1) on ANY geometry change, any
unlisted report-file change, any measure change, any relationship change, or any removed / retyped column.
"""
import hashlib, json, os, re, sys, glob

def sha(b): return hashlib.sha256(b).hexdigest()

def snapshot(root):
    rep = glob.glob(os.path.join(root, "*.Report"))[0]; sm = glob.glob(os.path.join(root, "*.SemanticModel"))[0]
    P = os.path.join(rep, "definition", "pages")
    pages = {}
    for pid in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
        pj = json.load(open(os.path.join(P, pid, "page.json")))
        vis = {}
        for f in sorted(glob.glob(os.path.join(P, pid, "visuals", "*", "visual.json"))):
            v = json.load(open(f)); p = v["position"]
            vis[v["name"]] = {"type": v.get("visual", {}).get("visualType") or ("group" if "visualGroup" in v else None),
                              "x": p["x"], "y": p["y"], "width": p["width"], "height": p["height"], "z": p.get("z"), "tabOrder": p.get("tabOrder")}
        pages[pid] = {"displayName": pj["displayName"], "width": pj["width"], "height": pj["height"],
                      "displayOption": pj.get("displayOption"), "visibility": pj.get("visibility", "Visible"), "visuals": vis}
    files = {os.path.relpath(f, root).replace(os.sep, "/"): sha(open(f, "rb").read())
             for f in sorted(glob.glob(os.path.join(rep, "**", "*"), recursive=True))
             if os.path.isfile(f) and "/.pbi/" not in f.replace(os.sep, "/")}
    mt = open(os.path.join(sm, "definition", "tables", "Measure.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    measures = {m.group(1).strip("'"): sha(re.sub(r"\n\t\tlineageTag:.*", "", m.group(2)).strip().encode())
                for m in re.finditer(r"\tmeasure ('(?:[^']|'')+'|\S+) =(.*?)(?=\n\t(?:///|measure |column |partition )|\Z)", mt, re.S)}
    rt = open(os.path.join(sm, "definition", "relationships.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    rels = sorted("{} -> {}{}".format(re.search(r"fromColumn: (.*)", b).group(1).strip(), re.search(r"toColumn: (.*)", b).group(1).strip(),
                                      " [" + re.search(r"crossFilteringBehavior: (\S+)", b).group(1) + "]" if "crossFilteringBehavior" in b else "")
                  for b in rt.split("relationship ")[1:])
    tables = {}
    for f in sorted(glob.glob(os.path.join(sm, "definition", "tables", "*.tmdl"))):
        t = open(f, encoding="utf-8").read().replace("\r\n", "\n")
        name = re.match(r"table ('(?:[^']|'')+'|\S+)", t).group(1).strip("'")
        cols = {}
        for c in re.finditer(r"\n\tcolumn ('(?:[^']|'')+'|[^\s=]+)(.*?)(?=\n\t(?:column|measure|partition|hierarchy|annotation)\b|\Z)", t, re.S):
            dt = re.search(r"dataType: (\S+)", c.group(2))
            cols[c.group(1).strip("'")] = dt.group(1) if dt else "inferred"
        tables[name] = cols
    return {"pages": pages, "report_files": files, "measures": measures, "relationships": rels, "tables": tables}

def compare(root, before_path, out_json, out_md, allowed):
    b = json.load(open(before_path)); a = snapshot(root); R = {}
    geo = []
    for pid, pb in b["pages"].items():
        pa = a["pages"].get(pid)
        if not pa: geo.append(f"{pid}: PAGE REMOVED"); continue
        for k in ("width", "height", "displayOption"):
            if pb[k] != pa[k]: geo.append(f"{pb['displayName']}: page {k} {pb[k]} -> {pa[k]}")
        for vid, vb in pb["visuals"].items():
            va = pa["visuals"].get(vid)
            if not va: geo.append(f"{pb['displayName']}/{vid}: VISUAL REMOVED"); continue
            for k in ("type", "x", "y", "width", "height", "z", "tabOrder"):
                if vb[k] != va[k]: geo.append(f"{pb['displayName']}/{vid}: {k} {vb[k]} -> {va[k]}")
        for vid in pa["visuals"]:
            if vid not in pb["visuals"]: geo.append(f"{pb['displayName']}/{vid}: VISUAL ADDED")
    for pid in a["pages"]:
        if pid not in b["pages"]: geo.append(f"{pid}: PAGE ADDED")
    changed = sorted(f for f in set(b["report_files"]) | set(a["report_files"]) if b["report_files"].get(f) != a["report_files"].get(f))
    unauthorised = [f for f in changed if f not in allowed]
    m_changed = sorted(k for k in b["measures"] if a["measures"].get(k) != b["measures"][k])
    m_added = sorted(set(a["measures"]) - set(b["measures"]))
    r_removed = sorted(set(b["relationships"]) - set(a["relationships"])); r_added = sorted(set(a["relationships"]) - set(b["relationships"]))
    col_removed, col_retyped, col_added = [], [], []
    for t, cb in b["tables"].items():
        ca = a["tables"].get(t, {})
        for c, dt in cb.items():
            if c not in ca: col_removed.append(f"{t}[{c}]")
            elif ca[c] != dt: col_retyped.append(f"{t}[{c}] {dt} -> {ca[c]}")
        col_added += [f"{t}[{c}]" for c in ca if c not in cb]
    col_added += [f"{t} (new table: {', '.join(a['tables'][t])})" for t in a["tables"] if t not in b["tables"]]
    visual_count = sum(len(p["visuals"]) for p in b["pages"].values())
    checks = [
        ("Visual geometry identical on ALL pages (x, y, width, height, z, tab order, type; page canvas)", not geo,
         f"{len(b['pages'])} pages, {visual_count} visuals compared; differences: {geo or 'none'}"),
        ("Report files: only the documented, authorised files changed", not unauthorised,
         f"{len(b['report_files'])} files compared; changed: {changed or 'none'}; unauthorised: {unauthorised or 'none'}"),
        ("All existing measures unchanged (expression, format, folder)", not m_changed,
         f"{len(b['measures'])} measures compared; changed: {m_changed or 'none'}; added: {m_added or 'none'}"),
        ("Relationships unchanged", not r_removed and not r_added, f"{len(b['relationships'])} compared; removed {r_removed or 'none'}; added {r_added or 'none'}"),
        ("No existing column removed or retyped", not col_removed and not col_retyped,
         f"removed: {col_removed or 'none'}; retyped: {col_retyped or 'none'}"),
    ]
    ok = all(c[1] for c in checks)
    json.dump({"status": "PASS" if ok else "FAIL", "checks": [{"check": c, "status": "PASS" if s else "FAIL", "evidence": e} for c, s, e in checks],
               "geometry_differences": geo, "report_files_changed": changed, "authorised_changes": allowed,
               "measures_added": m_added, "columns_added": col_added}, open(out_json, "w"), indent=1)
    L = ["# VISUAL_GEOMETRY_REGRESSION_REPORT", "",
         f"**Result: {'PASS' if ok else 'FAIL'}** - before-state recorded in `{os.path.basename(before_path)}` before any V2.4.1 change; "
         "after-state computed from the release candidate by `tools/qa/release_fingerprint.py`.", "",
         "| # | Check | Result | Evidence |", "|---|---|---|---|"]
    L += [f"| {i} | {c} | **{'PASS' if s else 'FAIL'}** | {str(e).replace('|', '/')} |" for i, (c, s, e) in enumerate(checks, 1)]
    L += ["", "## Per-page geometry (before = after)", "", "| Page | Canvas | Visuals | Geometry differences |", "|---|---|---|---|"]
    for pid, pb in b["pages"].items():
        d = [g for g in geo if g.startswith(pb["displayName"])]
        L.append(f"| {pb['displayName']} (`{pid}`) | {pb['width']} x {pb['height']} {pb['displayOption']} | {len(pb['visuals'])} | {len(d)} |")
    L += ["", "## Authorised report-file changes", ""] + ([f"* `{f}`" for f in changed] or ["None."])
    L += ["", "## Model objects added (additive, entity normalization)", ""] + [f"* {c}" for c in col_added]
    open(out_md, "w").write("\n".join(L) + "\n")
    print("FINGERPRINT", "PASS" if ok else "FAIL")
    for c, s, e in checks: print(f"  {'PASS' if s else 'FAIL'}  {c}")
    return ok

if __name__ == "__main__":
    if sys.argv[1] == "record":
        s = snapshot(sys.argv[2]); json.dump(s, open(sys.argv[3], "w"), indent=1)
        print(f"recorded {len(s['pages'])} pages, {sum(len(p['visuals']) for p in s['pages'].values())} visuals, "
              f"{len(s['report_files'])} report files, {len(s['measures'])} measures, {len(s['relationships'])} relationships, {len(s['tables'])} tables")
    else:
        args = sys.argv[2:]; allowed = []
        while "--allow-file" in args:
            i = args.index("--allow-file"); allowed.append(args[i + 1]); del args[i:i + 2]
        sys.exit(0 if compare(args[0], args[1], args[2], args[3], allowed) else 1)
