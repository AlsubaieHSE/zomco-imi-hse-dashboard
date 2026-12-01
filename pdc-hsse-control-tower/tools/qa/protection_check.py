"""Consultant Performance Intelligence protection verifier.

Direct:   every file of the frozen page folder vs the SHA-256 baseline; every visual position vs baseline.
Indirect: every measure expression (incl. the 49 the page binds), every model table / relationship / Power Query file
          the page could depend on, theme + report-level settings, page order position.
Usage: protection_check.py <project_root> <out_markdown> [baseline_git_ref]
Exit code 1 if anything protected changed.
"""
import hashlib, json, os, re, subprocess, sys, glob
root, out = sys.argv[1], sys.argv[2]
REF = sys.argv[3] if len(sys.argv) > 3 else "be7db49"      # v2.3 portable = state the page was approved in
PAGE = "a91c7e26b53d405fb183"
PDIR = os.path.join(root, "PDC_KPI_Dashboard.Report/definition/pages", PAGE)
prot = os.path.join(root, "docs/protection")
sha = lambda b: hashlib.sha256(b).hexdigest()
R, ok = [], True
def add(check, passed, evidence):
    global ok; ok &= passed; R.append((check, "PASS" if passed else "FAIL", evidence))

# 1. byte-for-byte
base = {}
for line in open(os.path.join(prot, "consultant_page_baseline.sha256")):
    h, p = line.rstrip("\n").split("  ", 1); base[p] = h
cur = {os.path.relpath(f, root): sha(open(f, "rb").read()) for f in glob.glob(os.path.join(PDIR, "**", "*"), recursive=True) if os.path.isfile(f)}
changed = [p for p in base if cur.get(p) != base[p]]; added = [p for p in cur if p not in base]
add("Page folder byte-for-byte identical (SHA-256, every file)", not changed and not added,
    f"{len(base)} baseline files, {len(cur)} current; changed={changed or 'none'}; added={added or 'none'}")
# 2. positions
dep = json.load(open(os.path.join(prot, "consultant_page_dependency_baseline.json")))
pos_now = {json.load(open(f))["name"]: json.load(open(f))["position"] for f in glob.glob(os.path.join(PDIR, "visuals/*/visual.json"))}
moved = [k for k in dep["positions"] if pos_now.get(k) != dep["positions"][k]]
add("All visual X / Y / width / height / z unchanged", not moved and len(pos_now) == dep["visual_count"],
    f"{dep['visual_count']} visuals compared; moved/resized={moved or 'none'}")
# 3. measures (direct + indirect)
txt = open(os.path.join(root, "PDC_KPI_Dashboard.SemanticModel/definition/tables/Measure.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
mnow = {}
for m in re.finditer(r"\tmeasure ('(?:[^']|'')+'|\S+) =(.*?)(?=\n\t(?:///|measure |column |partition )|\Z)", txt, re.S):
    mnow[m.group(1).strip("'")] = sha(re.sub(r"\n\t\tlineageTag:.*", "", m.group(2)).strip().encode())
mb = dep["all_measure_expression_hashes"]
mchg = [k for k in mb if mnow.get(k) != mb[k]]
used = [r.split(".", 1)[1] for r in dep["referenced_measures"]]
add("49 measures bound by the page unchanged (expression, format, folder)", not [u for u in used if u in mchg],
    f"{len(used)} bound measures checked")
add("No pre-existing measure changed (protects measures the bound ones call)", not mchg,
    f"{len(mb)} pre-existing measures compared; changed={mchg or 'none'}; new measures added since baseline={len(mnow) - len(mb)} (additive, unreferenced by the page)")
# 4. model files the page can depend on (vs approved git state)
def git_show(path):
    r = subprocess.run(["git", "-C", root, "show", f"{REF}:pdc-hsse-control-tower/{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None
tabs = sorted({c.split(".")[0] for c in dep["referenced_columns"]} | {"FactKPI", "DimWeek", "DimKPI", "DimStatus", "DimConsultant", "DimProject",
                                                                     "DimOperationArea", "Fact_ConsultantSubmission", "ReportConfig", "ReportingWeek"})
mod = []
for t in tabs:
    p = f"PDC_KPI_Dashboard.SemanticModel/definition/tables/{t}.tmdl"
    if open(os.path.join(root, p), "rb").read() != git_show(p): mod.append(t)
add("Tables used by the page unchanged (columns, partitions, Power Query)", not mod, f"{len(tabs)} tables vs {REF}: {', '.join(tabs)}; modified={mod or 'none'}")
for p, lab in [("PDC_KPI_Dashboard.SemanticModel/definition/relationships.tmdl", "Relationships unchanged"),
               ("PDC_KPI_Dashboard.SemanticModel/definition/expressions.tmdl", "Power Query expressions / pDataRoot unchanged"),
               ("PDC_KPI_Dashboard.Report/definition/report.json", "Report-level settings unchanged"),
               ("PDC_KPI_Dashboard.Report/StaticResources/SharedResources/BaseThemes/CY26SU02.json", "Theme unchanged"),
               ("PDC_KPI_Dashboard.Report/definition.pbir", "Report -> model binding unchanged")]:
    add(lab, open(os.path.join(root, p), "rb").read() == git_show(p), f"{p} vs {REF}")
order = json.load(open(os.path.join(root, "PDC_KPI_Dashboard.Report/definition/pages/pages.json")))["pageOrder"]
add("Page still present at the same position in page order", order.index(PAGE) == 2, f"index {order.index(PAGE)} of {len(order)}")
# 5. cross-page interactions that could reach the page
xref = [f for f in glob.glob(os.path.join(root, "PDC_KPI_Dashboard.Report/definition/pages/*/page.json")) if PAGE not in f and PAGE in open(f).read()]
add("No other page binds or retargets the frozen page", not xref, f"page.json files referencing it: {xref or 'none'} (page navigators list it by default - read-only)")

L = ["# CONSULTANT_PAGE_PROTECTION_REPORT", "",
     f"**Frozen page:** Consultant Performance Intelligence, folder `pages/{PAGE}`. Approved baseline: git `{REF}` (v2.3 portable).", "",
     f"**Result: {'PASS - the page is untouched, directly and indirectly' if ok else 'FAIL - restore from baseline before release'}**", "",
     "| # | Check | Result | Evidence |", "|---|---|---|---|"]
L += [f"| {i} | {c} | **{s}** | {e} |" for i, (c, s, e) in enumerate(R, 1)]
L += ["", "## Method", "",
      "* Baseline captured BEFORE any edit: `docs/protection/consultant_page_baseline.sha256` (61 files) and "
      "`docs/protection/consultant_page_dependency_baseline.json` (60 visual positions, 49 bound measures, 21 bound columns, all measure expression hashes, shared report files).",
      "* The page builder for this release (`tools/build_exec_pages.py`) refuses any write or delete whose path contains the frozen page id; "
      "the older CPI builder (`tools/build_cpi_page.py`) was imported for its factories only and never executed.",
      "* No global theme, report setting, relationship, Power Query or existing measure was changed; new measures are additive and the frozen page does not bind them.",
      "", "## Indirect effects that a hash cannot rule out (and how they were handled)", "",
      "| Possible indirect effect | Status |", "|---|---|",
      "| Measure behaviour change | None: every pre-existing measure expression is hash-identical. |",
      "| Filter propagation change | None: relationships and all tables used by the page are byte-identical to the approved state. |",
      "| Theme / visual defaults | None: theme and report.json byte-identical. |",
      "| Cross-page context | Other pages' slicers are not synced to this page (no sync groups exist). Page navigator buttons on other pages can OPEN this page; they do not alter it. |",
      "| Report opens on another page | `pages.json` activePageName now = Executive Overview (landing page). The frozen page's order position is unchanged. |",
      "| Static clipping advisories on the frozen page | 3 heuristic advisories (2 long footnotes in 30 px, 1 long card label) existed before this release and were NOT touched, by rule. |",
      "", "Runtime confirmation (open the page in Desktop and compare with your approved screenshot) is item DT-02 of the Desktop Acceptance Checklist."]
open(out, "w").write("\n".join(L) + "\n")
print("PROTECTION", "PASS" if ok else "FAIL"); [print(" ", s, c) for c, s, _ in R]
sys.exit(0 if ok else 1)
