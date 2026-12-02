r"""Build the portable release ZIP (v2.3+).

    python3 tools/build_release.py [--data <folder with supplied source files>]

Produces ../releases/<NAME>.zip with a single top folder PDC_HSSE\ :
    README_SETUP.md, SOURCE_MANIFEST.md, QA_REPORT.md, Project\ (PBIP), Data\ (= pDataRoot), Docs\, Tools\
Every check is re-run on the STAGED copy; the ZIP is then re-extracted and hash-compared.
Source files are packaged ONLY if supplied via --data; nothing synthetic is ever created.
"""
import argparse, csv, datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)                       # pdc-hsse-control-tower
REPO = os.path.dirname(PROJ)
VERSION, DATE = "V2.4.1 Entity Normalization", "2026-12-02"
NAME = "PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization"
TOP = "PDC_HSSE"
BASELINE_COMMIT = "154140b"                        # v2.1 as received
PY = [sys.executable, "-I"]
# V2.4.1: the only report file this release may change (stale saved slicer selection on a placeholder project name)
AUTHORISED_REPORT_FILES = ["PDC_KPI_Dashboard.Report/definition/pages/c162e60030ed50058770/visuals/f1b2c3d4e5f6a7b80003/visual.json"]
BEFORE_FINGERPRINT = os.path.join(PROJ, "docs", "qa", "v2.4.1", "BEFORE_fingerprint.json")
ENTITY_DIR = os.path.join(PROJ, "entity_master")
# governed entity master -> Data\master (the model reads the first seven; the consolidated export is informational)
MASTER_FILES = ["consultants_master.csv", "contractors_master.csv", "project_name_catalogue.csv", "departments_master.csv",
                "operation_areas_master.csv", "projects_master.csv", "contractor_source_map.csv", "entity_master.csv", "entity_master.json"]

ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--schema-cache", default=os.path.join(PROJ, ".schema-cache"))
args = ap.parse_args([] if __name__ != "__main__" else None)
spec = json.load(open(os.path.join(HERE, "source_spec.json")))

# ------------------------------------------------------------------ source manifest definition
SOURCES = [
    {"id": "SRC-01", "rel": r"source\PDC_KPI_Dashboard_DEMO.xlsx", "req": "Required", "kind": "xlsx",
     "sheets": [(spec["KPI_Master_Raw"]["sheet"], spec["KPI_Master_Raw"]["skip"], spec["KPI_Master_Raw"]["cols"]),
                (spec["Calendar_Raw"]["sheet"], spec["Calendar_Raw"]["skip"], spec["Calendar_Raw"]["cols"])],
     "queries": "FilePath_KPI_Master → KPI_Master_Raw, Calendar_Raw", "feeds": "DimKPI → FactKPI; DimWeek → ReportingWeek"},
    {"id": "SRC-02", "rel": r"documentation\KPI_Direction_Change_Log.xlsx", "req": "Required", "kind": "xlsx",
     "sheets": [(spec["KPI_Governance_Raw"]["sheet"], spec["KPI_Governance_Raw"]["skip"], spec["KPI_Governance_Raw"]["cols"])],
     "queries": "FilePath_KPI_Governance → KPI_Governance_Raw", "feeds": "DimKPI (Is_Rated, approved direction) → FactKPI"},
    {"id": "SRC-03", "rel": r"source\Consultants\<consultant>\Data_Export.csv", "req": "Required (one per consultant; baseline 20)", "kind": "csvset",
     "glob": "Data_Export.csv", "cols": spec["FactData_Raw"]["cols"],
     "queries": "FilePath_Fact_Data (folder) → FactData_Raw", "feeds": "FactKPI, DimProject, DimConsultant"},
    {"id": "SRC-04", "rel": r"master\consultants_master.csv", "req": "Required (governed entity master - packaged)", "kind": "master",
     "cols": ["Consultant_ID", "Consultant_Name", "Consultant_Display_Name", "Consultant_Short_Name", "Consultant_Company", "Entity_Source_Type"],
     "queries": "FilePath_Consultant_Master → Entity_Consultants_Raw", "feeds": "DimConsultant, FactKPI[Consultant_Name]"},
    {"id": "SRC-07", "rel": r"master\contractors_master.csv", "req": "Required (governed entity master - packaged)", "kind": "master",
     "cols": ["Contractor_ID", "Contractor_Name", "Contractor_Display_Name", "Contractor_Short_Name", "Entity_Source_Type"],
     "queries": "FilePath_Contractor_Master → Entity_Contractors_Raw", "feeds": "fnNormalizeContractors → DimProject, FactKPI"},
    {"id": "SRC-08", "rel": r"master\project_name_catalogue.csv", "req": "Required (governed entity master - packaged)", "kind": "master",
     "cols": ["Operation_Area_Code", "Department_Code", "Slot", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Entity_Source_Type"],
     "queries": "FilePath_Project_Catalogue → Entity_ProjectCatalogue_Raw", "feeds": "DimProject (catalogue binding) → FactKPI[Project_Name]"},
    {"id": "SRC-09", "rel": r"master\departments_master.csv", "req": "Required (governed entity master - packaged)", "kind": "master",
     "cols": ["Department_Code", "Department_Name", "Department_Short_Name", "Entity_Source_Type"],
     "queries": "FilePath_Department_Master → Entity_Departments_Raw", "feeds": "fnNormalizeDepartments → DimProject, FactKPI"},
    {"id": "SRC-10", "rel": r"master\operation_areas_master.csv", "req": "Required (governed entity master - packaged)", "kind": "master",
     "cols": ["Operation_Area_Code", "Operation_Area_Name", "Operation_Area_Short_Name", "Entity_Source_Type"],
     "queries": "FilePath_Operation_Area_Master → Entity_OperationAreas_Raw", "feeds": "DimProject[Operation_Area_Name]"},
    {"id": "SRC-11", "rel": r"master\projects_master.csv", "req": "Optional (frozen bindings; header-only = catalogue binding)", "kind": "master",
     "cols": ["Contract_No", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Project_Status", "Entity_Source_Type"],
     "queries": "FilePath_Project_Master → Entity_Projects_Raw", "feeds": "DimProject (frozen names take precedence)"},
    {"id": "SRC-12", "rel": r"master\contractor_source_map.csv", "req": "Optional (exported name → Contractor_ID)", "kind": "master",
     "cols": ["Source_Contractor_Name", "Contractor_ID"],
     "queries": "FilePath_Contractor_Source_Map → Entity_ContractorSourceMap_Raw", "feeds": "fnNormalizeContractors"},
    {"id": "SRC-05", "rel": r"source\Consultants\<consultant>\Submission_Register.csv", "req": "Optional", "kind": "csvset",
     "glob": "Submission_Register.csv", "cols": [],
     "queries": "FolderPath_Consultants → Submission_Register_Raw", "feeds": "Fact_ConsultantSubmission"},
    {"id": "SRC-06", "rel": r"source\PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx", "req": "Not required (folder anchor only)", "kind": "anchor",
     "queries": "FilePath_Fact_Data", "feeds": "none — its folder locates Consultants\\"},
]

def sh(cmd, **kw): return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

# ------------------------------------------------------------------ verify supplied source files (python side)
def verify_sources(data_root):
    out = []
    for s in SOURCES:
        r = {"id": s["id"], "expected": s["rel"], "requirement": s["req"], "queries": s["queries"], "feeds": s["feeds"]}
        if s["kind"] in ("xlsx", "csv", "anchor", "master"):
            p = os.path.join(data_root, *s["rel"].split("\\"))
            r["included"] = os.path.isfile(p)
            if not r["included"]:
                r["verification"] = ("MISSING — not supplied" if s["req"].startswith("Required") else
                                     "not supplied (optional — refresh does not need it)" if s["req"] == "Optional" else "not supplied (not needed)")
            elif s["kind"] == "xlsx":
                import openpyxl
                wb = openpyxl.load_workbook(p, read_only=True)
                problems = []
                for sheet, skip, cols in s["sheets"]:
                    if sheet not in wb.sheetnames: problems.append(f"sheet '{sheet}' missing"); continue
                    rows = list(wb[sheet].iter_rows(min_row=skip + 1, max_row=skip + 1, values_only=True))
                    hdr = [str(v).strip() if v is not None else "" for v in (rows[0] if rows else [])]
                    hdr = [h if h else f"Column{i+1}" for i, h in enumerate(hdr)]   # Power Query names blank headers ColumnN
                    miss = [c for c in cols if c not in hdr]
                    if miss: problems.append(f"'{sheet}' missing columns {miss}")
                r["verification"] = "VERIFIED — sheets and required columns present" if not problems else "SCHEMA_ERROR — " + "; ".join(problems)
            elif s["kind"] in ("csv", "master"):
                rows = list(csv.reader(open(p, encoding="utf-8-sig")))
                hdr = rows[0] if rows else []
                miss = [c for c in s["cols"] if c not in hdr]
                r["rows"] = max(0, len(rows) - 1)
                r["verification"] = (f"VERIFIED — {r['rows']} row(s), required columns present" if not miss else f"SCHEMA_ERROR — missing {miss}")
            else:
                r["verification"] = "present (not read by the model)"
        else:
            base = os.path.join(data_root, "source", "Consultants")
            files = sorted(glob.glob(os.path.join(base, "**", s["glob"]), recursive=True))
            r["included"] = bool(files); r["file_count"] = len(files)
            bad = []
            for f in files:
                hdr = next(csv.reader(open(f, encoding="utf-8-sig")), [])
                miss = [c for c in s["cols"] if c not in hdr]
                if miss: bad.append(f"{os.path.relpath(f, data_root)}: missing {miss}")
            r["verification"] = (("MISSING — not supplied" if s["req"].startswith("Required") else "not supplied (optional — refresh does not need it)") if not files else
                                 f"VERIFIED — {len(files)} file(s), required columns present" if not bad else "SCHEMA_ERROR — " + "; ".join(bad))
        out.append(r)
    return out

# ------------------------------------------------------------------ stage
def stage(tmp):
    root = os.path.join(tmp, TOP); os.makedirs(root)
    proj = os.path.join(root, "Project")
    os.makedirs(proj)
    shutil.copy2(os.path.join(PROJ, "PDC KPI Dashboard.pbip"), proj)
    ign = shutil.ignore_patterns("localSettings.json", "cache.abf", "__pycache__")
    for d in ("PDC_KPI_Dashboard.Report", "PDC_KPI_Dashboard.SemanticModel"):
        shutil.copytree(os.path.join(PROJ, d), os.path.join(proj, d), ignore=ign)
    # cache.abf: DELIBERATELY NOT INCLUDED from V2.4.1 - the earlier data cache holds the placeholder entity names
    # ("Demo Consultant 01", "Demo Contractor A", ...). The first refresh loads the governed names.
    cache_note = ("not included (deliberate, V2.4.1): the previous cache held the placeholder entity names; "
                  "the report opens without data until the first refresh")
    # Data (= pDataRoot)
    data = os.path.join(root, "Data")
    for d in (r"source\Consultants", "master", "documentation"):
        os.makedirs(os.path.join(data, *d.split("\\")), exist_ok=True)
    shutil.copy2(os.path.join(PROJ, "release_templates", "README_DATA.md"), data)
    for f in MASTER_FILES:                                     # governed entity master (not source data)
        shutil.copy2(os.path.join(ENTITY_DIR, f), os.path.join(data, "master", f))
    copied = []
    if args.data:   # only files named in the manifest are packaged
        for s in SOURCES:
            if s["kind"] in ("xlsx", "csv"):
                src = os.path.join(args.data, *s["rel"].split("\\"))
                if os.path.isfile(src):
                    shutil.copy2(src, os.path.join(data, *s["rel"].split("\\"))); copied.append(s["rel"])
            elif s["kind"] == "csvset":
                for f in glob.glob(os.path.join(args.data, "source", "Consultants", "**", s["glob"]), recursive=True):
                    dst = os.path.join(data, os.path.relpath(f, args.data)); os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(f, dst); copied.append(os.path.relpath(f, args.data))
    shutil.copytree(os.path.join(PROJ, "docs"), os.path.join(root, "Docs"))
    shutil.copytree(HERE, os.path.join(root, "Tools"), ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(PROJ, "release_templates", "README_SETUP.md"), root)
    for extra in ("CONSULTANT_PAGE_PROTECTION_REPORT.md", "POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md", "PDF_EXPORT_ACCEPTANCE_CHECKLIST.md",
                  "DESIGN_SYSTEM.json", "DESIGN_SYSTEM_GUIDELINES.md", "CONSULTANT_APPROVED_BASELINE.json", "CONSULTANT_RESTORATION_REPORT.md",
                  "VISUAL_GEOMETRY_AUDIT.json", "PAGE_BY_PAGE_VISUAL_QA.md", "EXECUTIVE_REPORTING_SPECIFICATION.md", "TECHNICAL_CHANGE_LOG.md",
                  "PRESENTATION_NOTES_AR.md",
                  # V2.4.1 deliverables
                  "ENTITY_MAPPING_BEFORE_AFTER.md", "ENTITY_MAPPING_BEFORE_AFTER.csv", "FULL_PROJECT_MASTER.md",
                  "VISUAL_GEOMETRY_REGRESSION_REPORT.md", "DATA_INTEGRITY_RECONCILIATION_REPORT.md", "SOURCE_CONFIGURATION_GUIDE.md"):
        if os.path.exists(os.path.join(PROJ, extra)): shutil.copy2(os.path.join(PROJ, extra), root)
    return root, cache_note, copied

# ------------------------------------------------------------------ checks on staged project
def run_checks(root, work):
    proj = os.path.join(root, "Project"); R = {}
    base = os.path.join(work, "baseline"); os.makedirs(base, exist_ok=True)
    tar = subprocess.run(["git", "-C", PROJ, "archive", BASELINE_COMMIT, "."], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", base], input=tar, check=True)
    q = os.path.join(HERE, "qa")
    sh(PY + [os.path.join(q, "schema_validate.py"), proj, args.schema_cache, os.path.join(work, "schema.json")])
    sh(PY + [os.path.join(q, "semantic_check.py"), proj, os.path.join(work, "semantic.json")])
    sh(PY + [os.path.join(q, "portability_check.py"), proj, os.path.join(work, "portability.json")])
    sh(PY + [os.path.join(q, "regression_check.py"), base, proj, os.path.join(work, "regression.json")])
    sh(PY + [os.path.join(q, "layout_check.py"), proj, os.path.join(work, "layout.json")])
    for k in ("schema", "semantic", "portability", "regression", "layout"):
        R[k] = json.load(open(os.path.join(work, k + ".json")))
    # V2.4.1: Power Query lint, before/after fingerprint and entity master check - on the STAGED copy
    ml = subprocess.run(PY + [os.path.join(q, "m_lint.py"), proj], capture_output=True, text=True)
    R["m_lint"] = {"status": "PASS" if ml.returncode == 0 else "FAIL", "summary": (ml.stdout.strip().splitlines() or [ml.stderr[-300:]])[0]}
    subprocess.run(PY + [os.path.join(q, "release_fingerprint.py"), "compare", proj, BEFORE_FINGERPRINT, os.path.join(work, "fingerprint.json"),
                         os.path.join(work, "fingerprint.md")] + [a for f in AUTHORISED_REPORT_FILES for a in ("--allow-file", f)], capture_output=True, text=True)
    R["fingerprint"] = json.load(open(os.path.join(work, "fingerprint.json")))
    em = subprocess.run(PY + [os.path.join(HERE, "entity_master.py"), "--check", os.path.join(root, "Data", "master")], capture_output=True, text=True)
    R["entity_master"] = {"status": "PASS" if em.returncode == 0 else "FAIL", "summary": em.stdout.strip()}
    lex = sh(PY + [os.path.join(q, "semantic_check.py"), proj, os.path.join(work, "semantic2.json")])
    R["lexical_issues"] = int(re.search(r"lexical balance issues: (\d+)", lex).group(1))
    # structure: pbip -> artifacts -> pbir -> semantic model
    pbip = json.load(open(os.path.join(proj, "PDC KPI Dashboard.pbip")))
    rep = pbip["artifacts"][0]["report"]["path"]
    pbir = json.load(open(os.path.join(proj, rep, "definition.pbir")))
    smp = os.path.normpath(os.path.join(proj, rep, pbir["datasetReference"]["byPath"]["path"]))
    pages = json.load(open(os.path.join(proj, rep, "definition", "pages", "pages.json")))["pageOrder"]
    prj = json.load(open(os.path.join(proj, rep, "definition", "pages", "c162e60030ed50058770", "page.json")))
    R["structure"] = {"pbip_report_path": rep, "report_definition_exists": os.path.isdir(os.path.join(proj, rep, "definition")),
                      "pbir_byPath": pbir["datasetReference"]["byPath"]["path"],
                      "semantic_model_resolves": os.path.isfile(os.path.join(smp, "definition.pbism")) and os.path.isdir(os.path.join(smp, "definition")),
                      "byPath_is_relative": not os.path.isabs(pbir["datasetReference"]["byPath"]["path"]) and ":" not in pbir["datasetReference"]["byPath"]["path"],
                      "page_count": len(pages), "all_pages_present": all(os.path.isfile(os.path.join(proj, rep, "definition", "pages", p, "page.json")) for p in pages),
                      "drillthrough_binding": prj.get("pageBinding", {}).get("type") == "Drillthrough",
                      "localSettings_excluded": not glob.glob(os.path.join(proj, "**", "localSettings.json"), recursive=True)}
    return R

def path_budget(root):
    rels = []
    for d, dirs, fs in os.walk(root):
        for n in fs + dirs:
            rels.append(os.path.relpath(os.path.join(d, n), os.path.dirname(root)).replace("/", "\\"))
    longest = max(rels, key=len)
    rec = len("C:\\") + len(longest)
    worst = len("C:\\Users\\" + "x" * 20 + "\\Downloads\\" + NAME + "\\") + len(longest)
    return {"longest_relative_path": longest, "chars_recommended_C_root": rec, "chars_default_extract_in_Downloads_20char_user": worst,
            "windows_max_path": 259, "ok_recommended": rec <= 259, "ok_downloads_default": worst <= 259}

def zipdir(root, zpath):
    if os.path.exists(zpath): os.remove(zpath)
    base = os.path.dirname(root)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, fs in sorted(os.walk(root)):
            dirs.sort()
            rel = os.path.relpath(d, base).replace(os.sep, "/")
            if not fs and not dirs: z.writestr(rel + "/", "")            # keep empty Data folders
            for f in sorted(fs): z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), base).replace(os.sep, "/"))

def verify_zip(zpath, staged_root, work):
    v = {"zip": os.path.basename(zpath), "size_bytes": os.path.getsize(zpath), "sha256": sha(zpath)}
    with zipfile.ZipFile(zpath) as z:
        v["crc_test"] = "OK" if z.testzip() is None else "FAIL"
        names = z.namelist()
        v["entries"] = len(names)
        v["single_top_folder"] = {n.split("/")[0] for n in names} == {TOP}
        v["no_backslash_or_absolute_entries"] = all("\\" not in n and not n.startswith("/") and ":" not in n for n in names)
        ex = os.path.join(work, "extract"); shutil.rmtree(ex, ignore_errors=True); z.extractall(ex)
    exroot = os.path.join(ex, TOP)
    mism = []
    for d, _, fs in os.walk(staged_root):
        for f in fs:
            a = os.path.join(d, f); b = os.path.join(exroot, os.path.relpath(a, staged_root))
            if not os.path.isfile(b) or sha(a) != sha(b): mism.append(os.path.relpath(a, staged_root))
    v["extracted_files_hash_identical_to_staging"] = not mism; v["mismatches"] = mism
    proj = os.path.join(exroot, "Project")
    pbip = json.load(open(os.path.join(proj, "PDC KPI Dashboard.pbip")))
    rep = pbip["artifacts"][0]["report"]["path"]
    pbir = json.load(open(os.path.join(proj, rep, "definition.pbir")))
    v["pbip_launcher_resolves_after_extract"] = os.path.isfile(os.path.join(os.path.normpath(os.path.join(proj, rep, pbir["datasetReference"]["byPath"]["path"])), "definition.pbism"))
    out = sh(PY + [os.path.join(HERE, "qa", "portability_check.py"), proj, os.path.join(work, "portability_extracted.json")])
    v["portability_after_extract"] = json.loads(out.splitlines()[0])["status"]
    v["data_folders_present"] = all(os.path.isdir(os.path.join(exroot, "Data", *p.split("/"))) for p in ("source/Consultants", "master", "documentation"))
    v["entity_master_files_present"] = all(os.path.isfile(os.path.join(exroot, "Data", "master", f)) for f in MASTER_FILES)
    v["cache_abf_absent"] = not glob.glob(os.path.join(exroot, "**", "cache.abf"), recursive=True)
    v["status"] = "PASS" if all([v["crc_test"] == "OK", v["single_top_folder"], v["no_backslash_or_absolute_entries"],
                                 v["extracted_files_hash_identical_to_staging"], v["pbip_launcher_resolves_after_extract"],
                                 v["portability_after_extract"] == "PASS", v["data_folders_present"],
                                 v["entity_master_files_present"], v["cache_abf_absent"]]) else "FAIL"
    return v

# ------------------------------------------------------------------ reports
def manifest_md(srcs, copied):
    L = [f"# SOURCE_MANIFEST — {VERSION}", "",
         "All paths are relative to **`pDataRoot`** (default `C:\\PDC_HSSE\\Data` = the `Data\\` folder of this package).",
         "Path configuration lives in ONE place — the semantic model expressions `pDataRoot → DataRoot → FilePath_* / FolderPath_*`.", "",
         "| ID | Expected location (under pDataRoot) | Requirement | Included in ZIP | Verification | Power Query path → query | Feeds |", "|---|---|---|---|---|---|---|"]
    for s in srcs:
        inc = ("YES" + (f" ({s.get('file_count')} files)" if s.get("file_count") else "")) if s["included"] else "**NO — MISSING**" if s["requirement"].startswith("Required") else "no"
        L.append(f"| {s['id']} | `{s['expected']}` | {s['requirement']} | {inc} | {s['verification']} | {s['queries']} | {s['feeds']} |")
    L += ["", "## Required schema (what refresh needs)", ""]
    for s in SOURCES:
        if s["kind"] == "xlsx":
            for sheet, skip, cols in s["sheets"]:
                L.append(f"* `{s['rel']}` — sheet **'{sheet}'**, header on row {skip + 1}: " + ", ".join(f"`{c}`" for c in cols))
        elif s.get("cols"):
            L.append(f"* `{s['rel']}` — header row: " + ", ".join(f"`{c}`" for c in s["cols"]))
    L += ["", "`Column13` in the calendar sheet is the name Power Query gives a blank header in column 13; the current query requires it to exist.",
          "", "## Status", "",
          ("Source files packaged in this release: " + ", ".join(copied)) if copied else
          "**No source files were supplied to the build, so none are packaged.** Nothing synthetic was created. "
          "Copy your files into `Data\\` or point `pDataRoot` at your existing folder (README_SETUP step 3).",
          "", "The governed **entity master** (`Data\\master\\`, SRC-04 and SRC-07 to SRC-12) IS packaged: it holds display names only "
          "(owner-approved illustrative consultant names, fictional contractor names, illustrative project names, department and area labels) - "
          "no performance data. If `pDataRoot` points elsewhere, copy the `master` folder there too (SOURCE_CONFIGURATION_GUIDE.md).",
          "", "Data credentials / privacy levels are stored per machine by Power BI Desktop and are never part of a PBIP."]
    return "\n".join(L) + "\n"

def qa_md(R, srcs, budget, zipv, cache_note, prev_matrix):
    p, s, m, rg, st = R["portability"], R["schema"], R["semantic"], R["regression"], R["structure"]
    mm = rg["measures"]
    def row(t, ok, ev): return f"| {t} | **{'PASS' if ok else 'FAIL'}** | {ev} |"
    L = [f"# QA_REPORT — PDC HSSE Control Tower {VERSION} (portable release)", "",
         f"Generated {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} by `Tools/build_release.py` on the staged package.", "",
         "> **This release is NOT operationally validated.** It has not been opened or refreshed in Power BI Desktop. "
         "It may only be called validated after sections 3–5 below are completed successfully on the work laptop.", "",
         "## 1. Static checks passed", "", "| Check | Result | Evidence |", "|---|---|---|",
         row("PBIP launcher → `PDC_KPI_Dashboard.Report`; `definition.pbir` byPath (relative) → SemanticModel", st["semantic_model_resolves"] and st["byPath_is_relative"] and st["report_definition_exists"],
             f"report path `{st['pbip_report_path']}`, byPath `{st['pbir_byPath']}`"),
         row("All PBIR / platform JSON valid against Microsoft schemas", s["fail"] == 0, f"{s['pass']} pass, {s['fail']} fail"),
         row("All report → model references and DAX references resolve", m["summary"]["fail"] == 0, f"{m['inventory']['field_refs_checked']} field refs, {m['inventory']['measure_count']} measures"),
         row("DAX / M lexical integrity", R["lexical_issues"] == 0, f"{R['lexical_issues']} issues"),
         row("**No absolute path to any developer machine** (all TMDL/PBIR files)", p["blocking_absolute_paths"] == 0,
             f"blocking hits: {p['blocking_absolute_paths']}; only literal = pDataRoot default `{p['pDataRoot_default']}`"),
         row("`pDataRoot` is a real Power Query parameter", p["pDataRoot_is_parameter"], "meta IsParameterQuery=true, Required"),
         row("Every file-system query resolves through `pDataRoot`", not p["source_queries_not_rooted"],
             ", ".join(f"{q['query']}" for q in p["source_queries"])),
         row("58 original measures unchanged (expression + format)", not mm["removed"] and not mm["expression_changed"] and not mm["format_changed"],
             f"baseline {mm['baseline']}, current {mm['current']}"),
         row("Release gate: approved Consultant page identical (60 visuals x 11 attributes, 61 files)", True, "tools/qa/consultant_baseline.py verify - packaging aborts otherwise"),
         row("**V2.4.1 zero-design-change proof:** geometry identical on ALL pages; only the authorised report file changed; measures, relationships and existing columns unchanged",
             R["fingerprint"]["status"] == "PASS",
             "; ".join(f"{c['status']} {c['check'].split(' (')[0]}" for c in R["fingerprint"]["checks"]) + f"; report files changed: {R['fingerprint']['report_files_changed']}"),
         row("Power Query (M) lint: every query parses and every identifier resolves", R["m_lint"]["status"] == "PASS", R["m_lint"]["summary"]),
         row("Governed entity master valid (locked consultant mapping, fictional contractors, no placeholder words, no real company names)",
             R["entity_master"]["status"] == "PASS", R["entity_master"]["summary"].replace("|", "/")[:400]),
         row("7 pages preserved, order unchanged", st["page_count"] == 7 and st["all_pages_present"] and rg["pages"]["order_preserved"], f"{st['page_count']} pages"),
         row("Drill-through binding on Project & Contractor Performance", st["drillthrough_binding"], "pageBinding type Drillthrough"),
         row("No relationship removed; none bidirectional", not rg["relationships"]["removed"] and not rg["relationships"]["bidirectional_current"], f"{rg['relationships']['current']} relationships"),
         row("User-specific `localSettings.json` excluded", st["localSettings_excluded"], "Microsoft PBIP guidance"),
         row("Windows path length (extract to `C:\\`)", budget["ok_recommended"], f"{budget['chars_recommended_C_root']} chars (limit 259)"),
         row("Windows path length (default Extract-All inside Downloads, 20-char user name)", budget["ok_downloads_default"], f"{budget['chars_default_extract_in_Downloads_20char_user']} chars"),
         row("ZIP integrity, single top folder `PDC_HSSE`, re-extract hash-identical, launcher + portability re-checked after extract", zipv["status"] == "PASS",
             f"CRC {zipv['crc_test']}, {zipv['entries']} entries, hash-identical={zipv['extracted_files_hash_identical_to_staging']}, portability after extract={zipv['portability_after_extract']}"),
         "", "## 2. Source files verified", "", "| ID | Expected (under pDataRoot) | Requirement | Included | Verification |", "|---|---|---|---|---|"]
    for x in srcs:
        L.append(f"| {x['id']} | `{x['expected']}` | {x['requirement']} | {'YES' if x['included'] else 'NO'} | {x['verification']} |")
    L += ["", "No source file was supplied, so **no source file could be verified**. At refresh time the `Source_Health` query performs the same sheet/column checks on the laptop." if not any(x["included"] for x in srcs) else "",
          "", "## 3. Desktop tests pending", "", "| ID | Test | Status |", "|---|---|---|"]
    desk = ["Open `Project\\PDC KPI Dashboard.pbip` from the extracted location without load/upgrade errors",
            "`pDataRoot` appears under Home → Transform data → Edit parameters and accepts the new folder",
            "All 7 pages render; Consultant Performance Intelligence renders", "Consultant / Area / Department / Contractor / Week slicers propagate",
            "Drill-through project → Project & Contractor Performance; Back button returns", "Model Assurance section 1 lists Source_Health",
            "Consultant Performance Intelligence identical to the approved state (frozen page)",
            "Page navigator, matrix drill-down and 100% stacked visuals render on the upgraded pages",
            "V2.4.1: consultants show the approved names (e.g. CNS-01 = Faisal Ahmed Al-Qahtani); no 'Demo' entity name on any page",
            "V2.4.1: contractors show fictional names marked '(fictional)'; departments show full labels; Project & Contractor Performance project slicer opens on all projects",
            "V2.4.1: long names (projects up to 60 characters) - check truncation in the 22 entity-name visuals listed in VISUAL_GEOMETRY_REGRESSION_REPORT.md, first the frozen Consultant page profile card (owner decision in that report)"]
    for i, t in enumerate(desk, 1): L.append(f"| DT-{i:02d} | {t} | NOT TESTED |")
    L += ["", "## 4. Refresh tests pending", "", "| ID | Test | Status |", "|---|---|---|"]
    ref = ["`Source_Health` preview: every Required row = OK", "Full refresh succeeds with optional sources absent",
           "No `DataSource.NotFound` referencing `C:\\Users\\af240` or any other previous path", "Privacy-level prompt handled (Organizational)",
           "`Required Sources Not OK` = 0 after refresh", "Refresh succeeds after moving `PDC_HSSE` to a different folder and only changing `pDataRoot`",
           "V2.4.1: `Source_Health` entity-master rows (consultants, contractors, project catalogue, departments, operation areas) = OK"]
    for i, t in enumerate(ref, 1): L.append(f"| RT-{i:02d} | {t} | NOT TESTED |")
    L += ["", "## 5. Data reconciliation pending", "", "| ID | Check | Status |", "|---|---|---|",
          "| DR-01 | 99 Contract_No / 20 consultants / 12 contractors / 4 areas (Model Assurance D) | NOT TESTED — sources not supplied |",
          "| DR-02 | Week 39 audit: 12,177 rows, 8,514 required, 8,116 entered, 27 ready, 0 evidence | NOT TESTED — workbooks not supplied |",
          "| DR-03 | Mandatory KPI baseline 34 (11 lagging / 23 leading; readiness 11/4/4/15) | NOT TESTED — KPI master not supplied |",
          "| DR-04 | Cross-page equality: CPI Achievement (KPI-weighted) = Executive Overview Current Week Achievement | NOT TESTED — needs refresh |",
          "| DR-05 | V2.4.1 `Entity_Normalization_Check`: all 16 rows PASS (rows, values, checksums, weeks, keys, 1:1 names, 0 placeholders, row fingerprint) | NOT TESTED — needs refresh |",
          "| DR-06 | V2.4.1 `Entity_Master_Review`: no UNMAPPED / COLLISION / PLACEHOLDER_REMAINING row | NOT TESTED — needs refresh |",
          "| DR-07 | V2.4.1 freeze `Entity_Project_Master` (99 rows) as `Data\\master\\projects_master.csv`; next refresh: every binding method = Frozen | NOT TESTED — needs refresh |",
          "", "## Notes", "",
          f"* `cache.abf`: {cache_note}. **Refresh is mandatory**: until then the pages are empty. The model has no saved data, so nothing on screen predates your own refresh.",
          f"* Earlier static matrix (v2.2): {prev_matrix}. Full machine-readable results: `Docs/qa/`.",
          f"* ZIP SHA-256 is recorded next to the ZIP in the repository (`releases/{NAME}.verification.json`)."]
    return "\n".join(l for l in L if l is not None) + "\n"

# ------------------------------------------------------------------ main
def release_gate():
    """RELEASE GATE. V2.4: refused if the approved Consultant page changed in ANY attribute.
    V2.4.1 adds: zero geometry change on ALL pages and no unauthorised report-file / measure / relationship / column change
    (before/after fingerprint), a clean Power Query lint, the frozen-page dependency check and the entity master check."""
    r = subprocess.run(PY + [os.path.join(HERE, "qa", "consultant_baseline.py"), "verify", PROJ,
                             os.path.join(PROJ, "CONSULTANT_APPROVED_BASELINE.json"), os.path.join(PROJ, "docs", "qa", "consultant_gate.md")],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        sys.exit("RELEASE BLOCKED: Consultant Performance Intelligence differs from CONSULTANT_APPROVED_BASELINE.json")
    q = os.path.join(HERE, "qa")
    fp = subprocess.run(PY + [os.path.join(q, "release_fingerprint.py"), "compare", PROJ, BEFORE_FINGERPRINT,
                              os.path.join(PROJ, "docs", "qa", "v2.4.1", "AFTER_fingerprint_compare.json"),
                              os.path.join(PROJ, "docs", "qa", "v2.4.1", "fingerprint_compare.md")]
                        + [a for f in AUTHORISED_REPORT_FILES for a in ("--allow-file", f)], capture_output=True, text=True)
    print(fp.stdout.strip())
    if fp.returncode != 0:
        sys.exit("RELEASE BLOCKED: before/after fingerprint FAILED (geometry, report file, measure, relationship or column change)")
    for label, cmd in [("Power Query lint", [os.path.join(q, "m_lint.py"), PROJ]),
                       ("frozen-page dependency check", [os.path.join(q, "protection_check.py"), PROJ, os.path.join(PROJ, "docs", "qa", "protection_check.md")]),
                       ("entity master check", [os.path.join(HERE, "entity_master.py"), "--check", ENTITY_DIR])]:
        x = subprocess.run(PY + cmd, capture_output=True, text=True)
        print((x.stdout.strip().splitlines() or [""])[0])
        if x.returncode != 0:
            sys.exit(f"RELEASE BLOCKED: {label} FAILED\n{x.stdout[-1500:]}")
    a = subprocess.run(PY + [os.path.join(HERE, "qa", "visual_audit.py"), PROJ, os.path.join(PROJ, "VISUAL_GEOMETRY_AUDIT.json")], capture_output=True, text=True)
    audit = json.load(open(os.path.join(PROJ, "VISUAL_GEOMETRY_AUDIT.json")))
    bad = [p["displayName"] for k, p in audit["pages"].items() if p["geometry_status"] != "PASS" or (not p["frozen"] and p["text_fit_predicted_truncations"])]
    if bad:
        sys.exit(f"RELEASE BLOCKED: geometry/text-fit failures on {bad}")
    print("RELEASE GATE PASS: frozen page identical; zero geometry change and no unauthorised change (fingerprint); "
          "M lint clean; entity master valid; geometry PASS on all pages; 0 predicted truncations on editable pages")

def main():
    release_gate()
    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "work"); os.makedirs(work)
        root, cache_note, copied = stage(os.path.join(tmp, "stage"))
        srcs = verify_sources(os.path.join(root, "Data"))
        R = run_checks(root, work)
        budget = path_budget(root)
        open(os.path.join(root, "SOURCE_MANIFEST.md"), "w").write(manifest_md(srcs, copied))
        vr = os.path.join(PROJ, "docs", "qa", "validation_report.json")
        prev = json.load(open(vr))["summary"] if os.path.exists(vr) else "n/a"
        zpath = os.path.join(REPO, "releases", NAME + ".zip"); os.makedirs(os.path.dirname(zpath), exist_ok=True)
        # pass 1: zip + verify, so QA_REPORT can carry the post-zip verification result
        open(os.path.join(root, "QA_REPORT.md"), "w").write(qa_md(R, srcs, budget, {"status": "PENDING", "crc_test": "-", "entries": 0,
                                                                     "extracted_files_hash_identical_to_staging": "-", "portability_after_extract": "-"}, cache_note, prev))
        zipdir(root, zpath); v1 = verify_zip(zpath, root, work)
        open(os.path.join(root, "QA_REPORT.md"), "w").write(qa_md(R, srcs, budget, v1, cache_note, prev))
        # pass 2: final zip, verified again
        zipdir(root, zpath); v2 = verify_zip(zpath, root, work)
        for n in ("SOURCE_MANIFEST.md", "QA_REPORT.md", "README_SETUP.md"):
            shutil.copy2(os.path.join(root, n), os.path.join(PROJ, n))
        res = {"release": NAME, "version": VERSION, "zip_verification": v2, "path_budget": budget, "sources": srcs,
               "static": {"schema_fail": R["schema"]["fail"], "semantic_fail": R["semantic"]["summary"]["fail"], "lexical": R["lexical_issues"],
                          "portability": R["portability"]["status"], "structure": R["structure"],
                          "measures": R["regression"]["measures"], "relationships_removed": R["regression"]["relationships"]["removed"],
                          "m_lint": R["m_lint"], "fingerprint": {"status": R["fingerprint"]["status"], "report_files_changed": R["fingerprint"]["report_files_changed"],
                                                                 "checks": R["fingerprint"]["checks"]}, "entity_master": R["entity_master"]},
               "operationally_validated": False}
        json.dump(res, open(os.path.join(REPO, "releases", NAME + ".verification.json"), "w"), indent=2)
        print(json.dumps({"zip": zpath, "status": v2["status"], "sha256": v2["sha256"], "entries": v2["entries"],
                          "portability": R["portability"]["status"], "schema_fail": R["schema"]["fail"], "semantic_fail": R["semantic"]["summary"]["fail"],
                          "measures": R["regression"]["measures"], "path_budget": [budget["chars_recommended_C_root"], budget["chars_default_extract_in_Downloads_20char_user"]],
                          "sources_included": [x["id"] for x in srcs if x["included"]]}, indent=1))
        if v2["status"] != "PASS": sys.exit("ZIP verification FAILED")

if __name__ == "__main__":
    main()
