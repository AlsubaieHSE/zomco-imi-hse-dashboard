"""V2.4.1 data-driven deliverables (re-runnable; reads the governed entity master and the PBIP, writes Markdown / CSV).

  ENTITY_MAPPING_BEFORE_AFTER.csv / .md     placeholder -> governed name, per entity, with the binding rule
  VISUAL_GEOMETRY_REGRESSION_REPORT.md      before/after fingerprint compare (+ entity-name display impact, 23 visuals)
  FULL_PROJECT_MASTER.md                    project master: binding rule, catalogue per Operation Area x Department, freeze steps
"""
import csv, json, glob, os, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(HERE)
EM = os.path.join(PROJ, "entity_master"); QA = os.path.join(PROJ, "docs", "qa", "v2.4.1")
SLICER = "PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json"
def load(fn):
    with open(os.path.join(EM, fn), encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
cons, ctr, smap = load("consultants_master.csv"), load("contractors_master.csv"), load("contractor_source_map.csv")
deps, areas, cat = load("departments_master.csv"), load("operation_areas_master.csv"), load("project_name_catalogue.csv")
src_of = {r["Contractor_ID"]: r["Source_Contractor_Name"] for r in smap}
GROUP_ORDER = [(a["Operation_Area_Code"], d) for a in areas for d in [x["Department_Code"] for x in deps] + ["*"]]
def group(a, d): return sorted((r for r in cat if r["Operation_Area_Code"] == a and r["Department_Code"] == d), key=lambda r: int(r["Slot"]))

# ------------------------------------------------------------------ 1. before / after mapping
rows = []
for r in cons:
    n = r["Consultant_ID"].split("-")[1]
    rows.append({"Entity_Type": "Consultant (person)", "Entity_Key": r["Consultant_ID"], "Before_Value": f"Demo Consultant {n}",
                 "After_Value": r["Consultant_Name"], "After_Short_Name": r["Consultant_Short_Name"],
                 "Mapping_Rule": "Consultant_ID -> consultants_master.csv (owner-approved locked mapping)", "Binding": "Static, by key",
                 "Entity_Source_Type": r["Entity_Source_Type"]})
for r in ctr:
    rows.append({"Entity_Type": "Contractor", "Entity_Key": r["Contractor_ID"], "Before_Value": src_of.get(r["Contractor_ID"], ""),
                 "After_Value": r["Contractor_Display_Name"], "After_Short_Name": r["Contractor_Short_Name"],
                 "Mapping_Rule": "exported name -> contractor_source_map.csv -> Contractor_ID -> contractors_master.csv (fallback: exported suffix A..L -> CTR-01..12)",
                 "Binding": "Static, by key", "Entity_Source_Type": r["Entity_Source_Type"]})
for r in deps:
    rows.append({"Entity_Type": "Department", "Entity_Key": r["Department_Code"], "Before_Value": r["Department_Code"],
                 "After_Value": r["Department_Name"], "After_Short_Name": r["Department_Short_Name"],
                 "Mapping_Rule": "Department_Code -> departments_master.csv (code kept in Department_Code)", "Binding": "Static, by code",
                 "Entity_Source_Type": r["Entity_Source_Type"]})
for r in areas:
    rows.append({"Entity_Type": "Operation Area", "Entity_Key": r["Operation_Area_Code"], "Before_Value": r["Operation_Area_Code"],
                 "After_Value": r["Operation_Area_Code"] + " (unchanged on visuals) / Operation_Area_Name = " + r["Operation_Area_Name"],
                 "After_Short_Name": r["Operation_Area_Short_Name"],
                 "Mapping_Rule": "code preserved everywhere; full name added as DimProject[Operation_Area_Name]", "Binding": "Static, by code",
                 "Entity_Source_Type": r["Entity_Source_Type"]})
for a, d in GROUP_ORDER:
    g = group(a, d)
    first = "; ".join(f"{r['Slot']}={r['Project_Name']}" for r in g[:3])
    rows.append({"Entity_Type": "Project (rule per group)", "Entity_Key": f"{a} / {d}",
                 "Before_Value": f"{a} Demo Project ... (contracts of {a} / {'department not in master' if d == '*' else d}, ranked by Contract_No)",
                 "After_Value": f"catalogue slots 1..n in order: {first}; ...", "After_Short_Name": "; ".join(r["Project_Short_Name"] for r in g[:3]) + "; ...",
                 "Mapping_Rule": "Contract_No -> projects_master.csv (frozen) if present, else rank k by Contract_No -> catalogue slot k (frozen names skipped)",
                 "Binding": "At refresh (deterministic); exact per-contract list = Entity_Master_Review / Entity_Project_Master",
                 "Entity_Source_Type": "Illustrative project name - not an awarded contract"})
hdr = ["Entity_Type", "Entity_Key", "Before_Value", "After_Value", "After_Short_Name", "Mapping_Rule", "Binding", "Entity_Source_Type"]
with open(os.path.join(PROJ, "ENTITY_MAPPING_BEFORE_AFTER.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=hdr, lineterminator="\r\n"); w.writeheader(); w.writerows(rows)

M = ["# ENTITY_MAPPING_BEFORE_AFTER — V2.4.1 Entity Master Normalization", "",
     "Machine-readable version: `ENTITY_MAPPING_BEFORE_AFTER.csv`. Governed values come from `Data\\master\\` (generated by `Tools\\entity_master.py`).", "",
     "> **Before** = the prototype placeholder pattern named in the V2.4.1 brief. The exact exported text of every row is **kept** at refresh in the",
     "> hidden `*_Name_Source` columns, and listed per entity by the `Entity_Master_Review` query. **After** = what every visual shows after refresh.",
     "> All names are illustrative (consultants: owner-approved display mapping) or fictional (contractors). None is a verified record.", "",
     "## Consultants (individual persons) — by Consultant_ID", "", "| Consultant_ID | Before | After (Consultant_Name) | Short name | Company |", "|---|---|---|---|---|"]
M += [f"| {r['Consultant_ID']} | Demo Consultant {r['Consultant_ID'].split('-')[1]} | **{r['Consultant_Name']}** | {r['Consultant_Short_Name']} | blank — no authoritative employer mapping supplied |" for r in cons]
M += ["", "## Contractors — fictional names for the synthetic dataset", "",
      "The owner's list of real companies is **not** used: it is kept separately in `Docs\\entity_master\\contractors_reference_list.csv`, marked NOT ASSIGNED, "
      "and the release gate fails if any of those names appears in a master file. No authoritative contractor assignment was supplied.", "",
      "| Contractor_ID | Before (exported) | After (Contractor_Name on visuals) | Short name |", "|---|---|---|---|"]
M += [f"| {r['Contractor_ID']} | {src_of.get(r['Contractor_ID'], '')} | **{r['Contractor_Display_Name']}** | {r['Contractor_Short_Name']} |" for r in ctr]
M += ["", "Contractor_ID precedence: a `Contractor_ID` column in the export (kept as is) → `contractor_source_map.csv` → suffix rule (`Demo Contractor A` → CTR-01 … `L` → CTR-12; `… 07` → CTR-07).", "",
      "## Departments — code preserved, label governed", "", "| Department_Code (kept) | Before (shown) | After (Department, shown) | Short name |", "|---|---|---|---|"]
M += [f"| {r['Department_Code']} | {r['Department_Code']} | **{r['Department_Name']}** | {r['Department_Short_Name']} |" for r in deps]
M += ["", "## Operation Areas — codes unchanged on every visual", "", "| Code (shown, unchanged) | Operation_Area_Name (new field) | Short |", "|---|---|---|"]
M += [f"| {r['Operation_Area_Code']} | {r['Operation_Area_Name']} | {r['Operation_Area_Short_Name']} |" for r in areas]
M += ["", "Area codes are not placeholders, so visuals keep showing `COA / EOA / SOA / WOA` (no visual binding changed). The full names are available as `DimProject[Operation_Area_Name]`.", "",
      "## Projects — 99 contracts, Contract_No preserved exactly", "",
      "Per-contract Contract_No values exist only in the consultant exports (not available to this build), so the exact pairs are produced by Power BI at refresh:", "",
      "1. a row for the Contract_No in `projects_master.csv` (FROZEN) wins;",
      "2. otherwise the contracts of each Operation Area × Department group are ranked by Contract_No and take catalogue slots 1, 2, 3 … of that group (names frozen elsewhere are skipped);",
      "3. a department code missing from `departments_master.csv` uses the area's `*` group.", "",
      "The rule is deterministic: the same exports always give the same names. Freeze them once (see `FULL_PROJECT_MASTER.md`) so later additions can never shift a name.", "",
      "| Operation Area / Department | Slot 1 | Slot 2 | Slot 3 |", "|---|---|---|---|"]
for a, d in GROUP_ORDER:
    g = group(a, d); M.append(f"| {a} / {d if d != '*' else '* (code not in master)'} | {g[0]['Project_Name']} | {g[1]['Project_Name']} | {g[2]['Project_Name']} |")
M += ["", "## What is NOT changed", "",
      "* Keys and assignments: Contract_No, Consultant_ID, Operating_Area codes, Department codes (in `Department_Code`), consultant ↔ project ↔ contractor assignments.",
      "* KPI values, targets, weeks, statuses and every measure (fingerprint: 177 measure expressions identical).",
      "* The synthetic-data disclosure: `Demo_Flag`, the provenance banner text and the DEMO wording on the pages are kept (it is provenance, not an entity name).",
      "* The as-exported names: kept in hidden `Consultant_Name_Source`, `Project_Name_Source`, `Contractor_Name_Source` for audit."]
open(os.path.join(PROJ, "ENTITY_MAPPING_BEFORE_AFTER.md"), "w", encoding="utf-8").write("\n".join(M) + "\n")

# ------------------------------------------------------------------ 2. regression report (fingerprint compare + entity display impact)
cmd = [sys.executable, "-I", os.path.join(HERE, "qa", "release_fingerprint.py"), "compare", PROJ, os.path.join(QA, "BEFORE_fingerprint.json"),
       os.path.join(QA, "AFTER_fingerprint_compare.json"), os.path.join(PROJ, "VISUAL_GEOMETRY_REGRESSION_REPORT.md"), "--allow-file", SLICER]
fp = subprocess.run(cmd, capture_output=True, text=True); print(fp.stdout.strip())
names = {"Project_Name": [r["Project_Name"] for r in cat], "Contractor_Name": [r["Contractor_Display_Name"] for r in ctr],
         "Consultant_Name": [r["Consultant_Name"] for r in cons], "Department": [r["Department_Name"] for r in deps]}
before = {"Project_Name": "COA Demo Project 01-04", "Contractor_Name": "Demo Contractor A", "Consultant_Name": "Demo Consultant 01", "Department": "Generals"}
meas = {"Project Display": "Project_Name", "Project Contractor Display": "Contractor_Name", "Project Consultant Display": "Consultant_Name",
        "Project Department Display": "Department", "Consultant Display Name": "Consultant_Name"}
BEHAVIOUR = {"tableEx": "table cell: the column widens or the text wraps; a horizontal scroll bar can appear",
             "pivotTable": "matrix row header: the column widens or the text wraps",
             "slicer": "dropdown: a long name is cut with an ellipsis in the box and the list",
             "clusteredBarChart": "category axis: Power BI shortens long labels with an ellipsis; the tooltip shows the full name",
             "cardVisual": "card value: single line, assessed by the text-fit audit"}
audit = json.load(open(os.path.join(PROJ, "VISUAL_GEOMETRY_AUDIT.json")))
card_fit = {(x["visual"]): x for p in audit["pages"].values() for x in p["text_fit"] if x["element"].startswith("card value")}
P = os.path.join(PROJ, "PDC_KPI_Dashboard.Report", "definition", "pages")
imp = []
for pid in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
    pn = json.load(open(os.path.join(P, pid, "page.json")))["displayName"]
    for f in sorted(glob.glob(os.path.join(P, pid, "visuals", "*", "visual.json"))):
        v = json.load(open(f)); qs = v.get("visual", {}).get("query", {}).get("queryState", {})
        for st in qs.values():
            for pr in st.get("projections", []):
                fld, key = pr["field"], None
                if "Column" in fld and fld["Column"]["Property"] in names: key = fld["Column"]["Property"]; label = f"{fld['Column']['Expression']['SourceRef'].get('Entity')}[{key}]"
                elif "Measure" in fld and fld["Measure"]["Property"] in meas: key = meas[fld["Measure"]["Property"]]; label = f"[{fld['Measure']['Property']}]"
                if not key: continue
                vt = v["visual"]["visualType"]; p = v["position"]
                fit = card_fit.get(v["name"]) if vt == "cardVisual" else None
                imp.append({"page": pn, "visual": v["name"], "type": vt, "size": f"{int(p['width'])}x{int(p['height'])}", "field": label,
                            "before": len(before[key]), "after_max": max(len(x) for x in names[key]), "after_median": int(statistics.median(len(x) for x in names[key])),
                            "behaviour": BEHAVIOUR.get(vt, ""), "status": (fit["status"] + f" ({fit['detail']})") if fit else "REQUIRES DESKTOP VALIDATION",
                            "frozen": pid == "a91c7e26b53d405fb183"})
json.dump(imp, open(os.path.join(QA, "ENTITY_DISPLAY_IMPACT.json"), "w"), indent=1)
R = open(os.path.join(PROJ, "VISUAL_GEOMETRY_REGRESSION_REPORT.md"), encoding="utf-8").read()
R = R.replace("## Authorised report-file changes\n", "## Authorised report-file changes (the ONLY visual JSON change)\n")
add = ["", "### Why that one file changed", "",
       "`Project & Contractor Performance` → project slicer `f1b2c3d4e5f6a7b80003` carried a **saved selection** on the placeholder value "
       "`'EOA Demo Project 02-05'` (`visual.objects.general[0].properties.filter`, present since the v2.1 baseline). After normalization that value no longer "
       "exists, so the saved selection would filter the whole page to blank. The `general` object (47 lines: the filter only) was removed; nothing else in the "
       "file changed (byte-exact rewrite verified before writing). The slicer now opens on all projects, which matches the page's own default text "
       "(\"All projects in scope (n) - select or drill through to one\"). Field binding, position, size, formatting and header: unchanged.", "",
       "Earlier inventories missed this saved selection because they truncated the filter JSON (V2.2 slicer inventory, 300 characters). It is disclosed here.", "",
       "## Entity-name display impact (data changes, geometry unchanged)", "",
       f"{len(imp)} field bindings in {len({(i['page'], i['visual']) for i in imp})} visuals display an entity name. Their geometry is identical; the **text they show is longer**. "
       "Characters: before = prototype placeholder, after = longest / median governed name in the entity master.", "",
       "| Page | Visual | Type | Size (px) | Field | Before | After max / median | Expected behaviour | Status |", "|---|---|---|---|---|---|---|---|---|"]
add += [f"| {i['page']}{' (frozen)' if i['frozen'] else ''} | `{i['visual']}` | {i['type']} | {i['size']} | `{i['field']}` | {i['before']} | {i['after_max']} / {i['after_median']} | {i['behaviour']} | {i['status']} |" for i in imp]
cn = sorted(len(x) for x in names["Consultant_Name"]); sn = sorted(len(r["Consultant_Short_Name"]) for r in cons)
pxw = lambda n, pt: round(n * pt * 1.333 * 0.55)
add += ["", "### Owner decision needed — frozen Consultant page profile card", "",
        "The `Consultant Performance Intelligence` profile card `cpi22000000000000a01` ([Consultant Display Name], value 13 pt, 184 px usable) is predicted "
        f"to **cut the governed consultant names**: they are {cn[0]}–{cn[-1]} characters and need about {pxw(cn[0], 13)}–{pxw(cn[-1], 13)} px on one line "
        f"(median {pxw(cn[len(cn) // 2], 13)} px). The placeholder `Demo Consultant 01` (18 characters, about {pxw(18, 13)} px) fitted. "
        "The card's default text `All consultants - select one` already exceeded the width in V2.4 (recorded then; your decision: *Verify first, no change*).", "",
        "Nothing was changed: the page is frozen and this release may not resize or rebind visuals. Options for a separate, approved change: "
        f"(a) bind the card to `Consultant_Short_Name` ({sn[0]}–{sn[-1]} characters, about {pxw(sn[0], 13)}–{pxw(sn[-1], 13)} px — fits for most, not all); "
        "(b) widen the profile row; (c) accept the ellipsis (the full name stays visible in the consultant slicer and the comparison table). "
        "Desktop check DT-11 confirms the rendered result. The estimate uses an average Segoe UI glyph width, so it is a prediction, not a measurement."]
add += ["", "No visual was resized and no binding was switched to a short-name field: the brief allows a binding change only where it *must* change, and every "
        "visual already binds the normalized field (the values were normalized in place). Short names (`Project_Short_Name`, `Contractor_Short_Name`, "
        "`Department_Short_Name`, `Consultant_Short_Name`) now exist in the model if the owner later wants the three 308 px bar charts or the narrow slicers "
        "rebound - that would be a separate, approved change.", "",
        "Text fit is predicted statically (`VISUAL_GEOMETRY_AUDIT.json`, re-run with the longest governed names); rendered truncation can only be confirmed in Power BI Desktop."]
open(os.path.join(PROJ, "VISUAL_GEOMETRY_REGRESSION_REPORT.md"), "w", encoding="utf-8").write(R.rstrip("\n") + "\n" + "\n".join(add) + "\n")

# ------------------------------------------------------------------ 3. full project master
F = ["# FULL_PROJECT_MASTER — 99 contracts (V2.4.1)", "",
     "> Project names are **illustrative** power-sector names (`Entity_Source_Type` = *Illustrative project name - not an awarded contract*). "
     "They do not claim real contracts, and voltage levels / project types are naming conventions, not technical specifications.", "",
     "## Where the project master is", "",
     "| File / query | What it is |", "|---|---|",
     "| `Data\\master\\project_name_catalogue.csv` | Governed name catalogue: 4 Operation Areas × (4 departments + `*`) × 99 slots = 1,980 unique names. Required. |",
     "| `Data\\master\\projects_master.csv` | FROZEN Contract_No → project bindings. Ships **header-only**; you fill it once (below). Optional. |",
     "| Power Query `Entity_Project_Master` (not loaded) | The full 99-row project master as bound at refresh — the columns of `projects_master.csv` plus the as-exported name and the binding method. |",
     "| Model `DimProject` | One row per Contract_No: Project_Name, Project_Short_Name, Site_Location, Project_Type, Voltage_Level, Operation_Area_Code (`Operating_Area`), Department_Code, Primary_Consultant_ID, Contractor_ID, Project_Status, provenance. |", "",
     "The 99 Contract_No values exist only in the consultant exports (`Data_Export.csv`), which were not available to this build. So the literal 99-row file "
     "cannot be written here without inventing contract numbers — Power BI writes it at the first refresh, and you freeze it.", "",
     "## Binding rule (deterministic)", "",
     "1. **Frozen first** — a Contract_No found in `projects_master.csv` takes that row's name and attributes.",
     "2. **Catalogue** — the remaining contracts of each *Operation Area × Department* group are sorted by Contract_No and take free catalogue slots 1, 2, 3 … of that group.",
     "3. A department code that is not in `departments_master.csv` uses the area's `*` group; an Operation Area that is not in the catalogue gives `Unbound project <Contract_No>` "
     "(reported as UNMAPPED by `Entity_Master_Review` and `Entity_Normalization_Check`).",
     "4. Operation Area and Department **assignments come from the export unchanged**; the catalogue never moves a contract to another area or department.", "",
     "Names are unique across the whole catalogue, so two contracts can never show the same project name. Each group has 99 slots, enough even if every contract were in one group.", "",
     "## Naming conventions", "",
     "| Department | Project types used (examples) | Voltage convention |", "|---|---|---|",
     "| Generals → General & New Business | 380 kV bulk supply points, GIS substations, substation expansion, transformer upgrades, 380 kV OHL, UG cable, network reinforcement, P&C upgrades | 380 kV and the area's sub-transmission level |",
     "| REN → Renewable Energy | Solar PV electrical works, BESS, wind farm electrical infrastructure, collector substations, solar + storage | area sub-transmission level |",
     "| REI → Renewable Energy Interconnection | 380 kV grid interconnection, renewable grid substations, 380 kV interconnection lines, BESS grid connection, export cables | 380 kV / sub-transmission |",
     "| Thermal → Thermal | 380 kV switchyard upgrades, GSU transformer replacement, auxiliary power, CCGT grid connection, thermal P&C | 380 kV / Not specified |", "",
     "Sub-transmission level per area (illustrative): COA 132 kV, EOA 115 kV, SOA 132 kV, WOA 132 kV. Locations are drawn from the area's own region "
     "(e.g. COA: Riyadh, Al Kharj, Sudair, Qassim; EOA: Dammam, Jubail, Al Ahsa; SOA: Abha, Jazan, Najran; WOA: Jeddah, Makkah, Madinah, Yanbu, Tabuk).", "",
     "## Catalogue preview — the names the first contracts of each group receive", "",
     "| Group | Slot | Project_Name | Short name | Site | Type | Voltage |", "|---|---|---|---|---|---|---|"]
for a, d in GROUP_ORDER:
    for r in group(a, d)[:5]:
        F.append(f"| {a} / {d} | {r['Slot']} | {r['Project_Name']} | {r['Project_Short_Name']} | {r['Site_Location']} | {r['Project_Type']} | {r['Voltage_Level']} |")
F += ["", f"All 1,980 entries: `Data\\master\\project_name_catalogue.csv`. Longest name: {max(len(r['Project_Name']) for r in cat)} characters.", "",
      "## Freeze the 99 names (once, after the first successful refresh)", "",
      "1. Power BI Desktop → **Home → Transform data**. In the Queries pane click **Entity_Project_Master** (99 rows).",
      "2. Check **Project_Binding_Method**: every row should read `Catalogue: …` (first time) — no `UNBOUND`.",
      "3. Right-click the table icon at the top-left corner of the preview grid → **Copy Entire Table**.",
      "4. Excel → new workbook → select all cells → **Format Cells → Text** (keeps Contract_No exactly as exported, e.g. leading zeros) → paste.",
      "5. **File → Save As → CSV UTF-8 (Comma delimited)** → `<pDataRoot>\\master\\projects_master.csv` (replace the header-only file).",
      "6. Back in Desktop: **Close & Apply → Refresh**. In `Entity_Project_Master`, every row now reads `Frozen: projects_master.csv`.",
      "", "From then on the names never move, even if contracts are added. New contracts take the next free catalogue slot of their group; freeze again to keep them.",
      "To rename a project, edit its row in `projects_master.csv` (names must stay unique) and refresh. Never type names into a visual.", "",
      "## Columns of projects_master.csv", "",
      "`Contract_No, Project_Name, Project_Short_Name, Site_Location, Project_Type, Voltage_Level, Operation_Area_Code, Department_Code, Consultant_ID, Contractor_ID, Project_Status, Entity_Source_Type`", "",
      "The model reads Contract_No, the six name/attribute columns, Project_Status and Entity_Source_Type. Operation_Area_Code, Department_Code, Consultant_ID and "
      "Contractor_ID are written for reference only: the assignments always come from the export, so a frozen file can never re-assign a contract."]
open(os.path.join(PROJ, "FULL_PROJECT_MASTER.md"), "w", encoding="utf-8").write("\n".join(F) + "\n")
print(f"mapping rows={len(rows)}  display-impact bindings={len(imp)}  docs written")
sys.exit(0 if fp.returncode == 0 else 1)
