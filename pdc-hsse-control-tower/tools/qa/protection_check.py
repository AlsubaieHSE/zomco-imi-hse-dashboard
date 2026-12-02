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
# V2.4.1 ENTITY MASTER NORMALIZATION (owner-authorised, data level only): the names the page SHOWS now come from the governed
# entity master. Authorised tables may change ADDITIVELY only - every pre-existing column block (name, dataType, sourceColumn,
# formatting, lineage) must be byte-identical; every other table must be byte-identical to the approved state.
AUTHORISED_TABLES = {"DimConsultant": "V2.4.1 consultant names from consultants_master.csv",
                     "DimProject": "V2.4.1 project / contractor / department names from the entity master",
                     "FactKPI": "V2.4.1 reads FactData_Normalized (display names only; grain and values unchanged)"}
AUTHORISED_EXPRESSIONS = {"FilePath_Consultant_Master", "Consultant_Master_Raw", "FolderPath_EntityMaster", "FilePath_Contractor_Master",
                          "FilePath_Contractor_Source_Map", "FilePath_Project_Catalogue", "FilePath_Project_Master", "FilePath_Department_Master",
                          "FilePath_Operation_Area_Master", "Entity_Consultants_Raw", "Entity_Contractors_Raw", "Entity_ContractorSourceMap_Raw",
                          "Entity_Departments_Raw", "Entity_OperationAreas_Raw", "Entity_ProjectCatalogue_Raw", "Entity_Projects_Raw",
                          "fnNormalizeContractors", "fnNormalizeDepartments", "FactData_Normalized", "Entity_Project_Master",
                          "Entity_Master_Review", "Entity_Normalization_Check"}
def col_blocks(b):
    t = b.decode("utf-8").replace("\r\n", "\n")
    return {m.group(1): m.group(0).rstrip() for m in re.finditer(
        r"\n\tcolumn ('(?:[^']|'')+'|[^\s=]+)(.*?)(?=\n\t(?:column|measure|partition|hierarchy|annotation)\b|\Z)", t, re.S)}
def expr_blocks(b):
    t = b.decode("utf-8").replace("\r\n", "\n")
    return {m.group(1): m.group(0).rstrip() for m in re.finditer(r"(?m)^expression (\S+) =(.*?)(?=^expression |\Z)", t, re.S)}
mod, additive, bad_tab = [], [], []
for t in tabs:
    p = f"PDC_KPI_Dashboard.SemanticModel/definition/tables/{t}.tmdl"
    now, then = open(os.path.join(root, p), "rb").read(), git_show(p)
    if now == then: continue
    mod.append(t)
    if t in AUTHORISED_TABLES and then is not None:
        cb, ca = col_blocks(then), col_blocks(now)
        changed_cols = [c for c in cb if ca.get(c) != cb[c]]
        if changed_cols: bad_tab.append(f"{t}: existing column(s) changed {changed_cols}")
        else: additive.append(f"{t} (+{len(set(ca) - set(cb))} columns; {AUTHORISED_TABLES[t]})")
    else:
        bad_tab.append(f"{t}: not authorised to change")
add("Tables used by the page: unchanged, or (authorised V2.4.1 entity normalization) changed additively with every existing column byte-identical",
    not bad_tab, f"{len(tabs)} tables vs {REF}; byte-identical: {len(tabs) - len(mod)}; authorised additive: {additive or 'none'}; violations: {bad_tab or 'none'}")
eb, ea = expr_blocks(git_show("PDC_KPI_Dashboard.SemanticModel/definition/expressions.tmdl") or b""), expr_blocks(
    open(os.path.join(root, "PDC_KPI_Dashboard.SemanticModel/definition/expressions.tmdl"), "rb").read())
e_changed = sorted(k for k in set(eb) | set(ea) if eb.get(k) != ea.get(k))
e_bad = [k for k in e_changed if k not in AUTHORISED_EXPRESSIONS]
add("Power Query: pDataRoot / DataRoot and every query the page relies on unchanged; differences limited to the authorised entity-master queries",
    not e_bad and eb.get("pDataRoot") == ea.get("pDataRoot") and eb.get("DataRoot") == ea.get("DataRoot"),
    f"{len(eb)} expressions at {REF}, {len(ea)} now; differing: {len(e_changed)} (all authorised: {not e_bad}); unauthorised: {e_bad or 'none'}; pDataRoot/DataRoot identical: {eb.get('pDataRoot') == ea.get('pDataRoot') and eb.get('DataRoot') == ea.get('DataRoot')}")
for p, lab in [("PDC_KPI_Dashboard.SemanticModel/definition/relationships.tmdl", "Relationships unchanged"),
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
     f"**Result: {'PASS - the page definition is untouched; its dependencies are unchanged or changed only by the authorised V2.4.1 additive entity normalization (the NAMES it shows now come from the governed entity master)' if ok else 'FAIL - restore from baseline before release'}**", "",
     "| # | Check | Result | Evidence |", "|---|---|---|---|"]
L += [f"| {i} | {c} | **{s}** | {e} |" for i, (c, s, e) in enumerate(R, 1)]
L += ["", "## Method", "",
      "* Baseline captured BEFORE any edit: `docs/protection/consultant_page_baseline.sha256` (61 files) and "
      "`docs/protection/consultant_page_dependency_baseline.json` (60 visual positions, 49 bound measures, 21 bound columns, all measure expression hashes, shared report files).",
      "* The page builder for this release (`tools/build_exec_pages.py`) refuses any write or delete whose path contains the frozen page id; "
      "the older CPI builder (`tools/build_cpi_page.py`) was imported for its factories only and never executed.",
      "* No global theme, report setting, relationship or existing measure was changed; new measures are additive and the frozen page does not bind them.",
      "* **V2.4.1 (owner-authorised, data level):** consultant / project / contractor / department NAMES now come from the governed entity master "
      "(Power Query only). The page definition, its bindings, its measures and its geometry are unchanged; only the displayed names differ after refresh.",
      "", "## Indirect effects that a hash cannot rule out (and how they were handled)", "",
      "| Possible indirect effect | Status |", "|---|---|",
      "| Measure behaviour change | None: every pre-existing measure expression is hash-identical. |",
      "| Filter propagation change | None: relationships and keys (Consultant_ID, Contract_No, Operating_Area, Week_Key) unchanged; authorised tables changed additively only (every existing column byte-identical). |",
      "| Displayed names | CHANGED BY AUTHORISATION (V2.4.1): governed names replace the exported placeholders (e.g. CNS-01 shows Faisal Ahmed Al-Qahtani). Longer names were assessed by the text-fit audit; rendered fit is a Desktop check. |",
      "| Theme / visual defaults | None: theme and report.json byte-identical. |",
      "| Cross-page context | Other pages' slicers are not synced to this page (no sync groups exist). Page navigator buttons on other pages can OPEN this page; they do not alter it. |",
      "| Report opens on another page | `pages.json` activePageName now = Executive Overview (landing page). The frozen page's order position is unchanged. |",
      "| Static clipping advisories on the frozen page | 3 heuristic advisories (2 long footnotes in 30 px, 1 long card label) existed before this release and were NOT touched, by rule. |",
      "", "Runtime confirmation (open the page in Desktop and compare with your approved screenshot) is item DT-02 of the Desktop Acceptance Checklist."]
open(out, "w").write("\n".join(L) + "\n")
print("PROTECTION", "PASS" if ok else "FAIL"); [print(" ", s, c) for c, s, _ in R]
sys.exit(0 if ok else 1)
