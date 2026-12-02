"""Consultant Performance Intelligence: approved baseline + release gate.

  consultant_baseline.py record <project_root> <commit_ref> <out.json>   -> writes CONSULTANT_APPROVED_BASELINE.json
  consultant_baseline.py verify <project_root> <baseline.json> [report.md] -> exit 1 on ANY unauthorised change

Per visual it fingerprints: type, x, y, width, height, z, tabOrder, formatting (objects + visualContainerObjects),
query/bindings, filters, and the full canonical definition; plus SHA-256 of every file in the page folder and page.json.
"""
import hashlib, json, os, sys, glob, datetime

PAGE = "a91c7e26b53d405fb183"
def canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
def h(o): return hashlib.sha256((o if isinstance(o, bytes) else canon(o).encode())).hexdigest()

def snapshot(root):
    pdir = os.path.join(root, "PDC_KPI_Dashboard.Report", "definition", "pages", PAGE)
    files = {os.path.relpath(f, pdir).replace(os.sep, "/"): h(open(f, "rb").read())
             for f in sorted(glob.glob(os.path.join(pdir, "**", "*"), recursive=True)) if os.path.isfile(f)}
    pj = json.load(open(os.path.join(pdir, "page.json")))
    vis = {}
    for f in sorted(glob.glob(os.path.join(pdir, "visuals", "*", "visual.json"))):
        v = json.load(open(f)); p = v["position"]; vv = v.get("visual", {})
        vis[v["name"]] = {"type": vv.get("visualType"), "x": p["x"], "y": p["y"], "width": p["width"], "height": p["height"],
                          "z": p.get("z"), "tabOrder": p.get("tabOrder"),
                          "formatting_sha256": h({"objects": vv.get("objects"), "visualContainerObjects": vv.get("visualContainerObjects")}),
                          "bindings_sha256": h(vv.get("query")), "filters_sha256": h(v.get("filterConfig")),
                          "definition_sha256": h(v)}
    return {"page": {"id": PAGE, "displayName": pj["displayName"], "width": pj["width"], "height": pj["height"],
                     "displayOption": pj.get("displayOption"), "page_json_sha256": h(pj)},
            "visuals": vis, "files": files}

def record(root, ref, out):
    snap = snapshot(root)
    doc = {"title": "CONSULTANT_APPROVED_BASELINE", "approved_version": "v2.2 sections A-G (confirmed by the report owner)",
           "git_commit_first_introduced": "e034f3d", "git_commit_baseline_recorded_at": ref,
           "identical_in_releases": ["PDC_PowerBI_V2_2_Consultant_Performance_2026-12-01.zip", "PDC_PowerBI_V2_3_Portable_2026-12-01.zip",
                                     "PDC HSSE Control Tower V2.3 - Executive Experience Upgrade.zip"],
           "recorded_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "visual_count": len(snap["visuals"]), "file_count": len(snap["files"]), **snap}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"recorded {len(snap['visuals'])} visuals, {len(snap['files'])} files")

def verify(root, base_path, report=None):
    base = json.load(open(base_path)); cur = snapshot(root); issues = []
    for k in ("width", "height", "displayOption", "page_json_sha256"):
        if base["page"][k] != cur["page"][k]: issues.append(f"page.{k}: {base['page'][k]} -> {cur['page'][k]}")
    for vid, b in base["visuals"].items():
        c = cur["visuals"].get(vid)
        if not c: issues.append(f"{vid}: visual REMOVED"); continue
        for k in ("type", "x", "y", "width", "height", "z", "tabOrder", "formatting_sha256", "bindings_sha256", "filters_sha256", "definition_sha256"):
            if b[k] != c[k]: issues.append(f"{vid}: {k} changed ({b[k]} -> {c[k]})")
    for vid in cur["visuals"]:
        if vid not in base["visuals"]: issues.append(f"{vid}: visual ADDED")
    for f, hh in base["files"].items():
        if cur["files"].get(f) != hh: issues.append(f"file changed/missing: {f}")
    for f in cur["files"]:
        if f not in base["files"]: issues.append(f"file added: {f}")
    ok = not issues
    if report:
        L = ["# Consultant page release gate", "", f"**{'PASS' if ok else 'FAIL'}** - {len(base['visuals'])} visuals x 11 attributes and {len(base['files'])} files compared "
             f"with `{os.path.basename(base_path)}` (approved v2.2, commit {base['git_commit_first_introduced']}).", ""]
        L += [f"* {i}" for i in issues] or ["No unauthorised change in type, X, Y, width, height, z-order, tab order, formatting, bindings, filters, definition or file bytes."]
        open(report, "w").write("\n".join(L) + "\n")
    print("CONSULTANT GATE", "PASS" if ok else "FAIL", f"({len(issues)} issue(s))")
    for i in issues[:20]: print("  ", i)
    return ok

if __name__ == "__main__":
    if sys.argv[1] == "record": record(sys.argv[2], sys.argv[3], sys.argv[4])
    else: sys.exit(0 if verify(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None) else 1)
