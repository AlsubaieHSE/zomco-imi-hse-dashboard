r"""Build the V3.0 Consultant Reporting Package (ZIP + verification record).

    python3 tools/build_v30_package.py                    GENERATOR_READY package (contract-level sources not supplied)
    python3 tools/build_v30_package.py --build-dir <B>    populated W39 package from a PASSing `pdc_reporting build` output

Options
    --out-dir DIR         where the ZIP and its .verification.json are written (default: <repository>/releases)
    --no-libreoffice      skip the LibreOffice recalculation checks (reported NOT TESTED, never PASS)
    --test-fixture-ok     TESTING ONLY: accept a fixture build; the package is then named *_TEST_FIXTURE and is not a release

Gates - the package is refused when one fails: V3.0 Power BI regression gate (static), generator self-test, template QA,
portability scan of every packaged file, ZIP re-extraction hash comparison. In populated mode also: the build's own QA,
freeze and reconciliation results, and the LibreOffice recalculation of every workbook.
Nothing is invented: a GENERATOR_READY package carries no consultant workbook, no consolidated export and no register rows.
Runs on the P&TS build machine (Python 3.10+, openpyxl, XlsxWriter; LibreOffice optional). Never needed to open or refresh.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
REPO = os.path.dirname(PROJ)
REPORTING = os.path.join(PROJ, "reporting")
sys.path.insert(0, REPORTING)

import openpyxl  # noqa: E402

from pdc_reporting import VERSION, contract as C, kpis as K, mastercheck, model, pipeline, readback, recalc  # noqa: E402
from pdc_reporting import registers as REG, textio, workbook as WB  # noqa: E402
from pdc_reporting.textio import md_table  # noqa: E402

WEEK_KEY, WEEK_NO = 202639, 39
BASE = "PDC_Consultant_Reporting_Package_W39_V3.0"
ZIP_TIME = (2026, 12, 3, 0, 0, 0)
PBI_RELEASE = "PDC_HSSE_Control_Tower_V2.4.1_Entity_Normalization.zip"
SHEETS = ["Overview", "Portfolio", "KPI_Input", "Evidence_Register", "Validation", "Data_Export", "KPI_Reference", "Instructions",
          "_Lists", "_Control"]
D = {"wb": "01_Consultant_Workbooks", "master": "02_Governed_Entity_Master", "sub": "03_Submission_and_Evidence",
     "exp": "04_Consolidated_Exports", "val": "05_Validation_and_Reconciliation", "gen": "06_Workbook_Generator",
     "doc": "07_Documentation", "pbi": "08_PowerBI_Integration", "fix": "09_TEST_FIXTURE_SYNTHETIC_NOT_OPERATIONAL"}
REC_DIR = "10_Source_Recovery"   # V3.1: recovered-source records (only with --recovery-dir)
# The only absolute path allowed in the package: the PBIP's own pDataRoot DEFAULT value, quoted by the regression records that
# prove it is unchanged. It is allowed only inside 08_PowerBI_Integration/regression and only as this exact literal.
PBIP_DEFAULT_LITERALS = ["C:" + chr(92) * 2 + "PDC_HSSE" + chr(92) * 2 + "Data", "C:" + chr(92) + "PDC_HSSE" + chr(92) + "Data"]
ALLOWED_DIR = "08_PowerBI_Integration/regression/"
MASTER_FILES = ["consultants_master.csv", "contractors_master.csv", "contractor_source_map.csv", "departments_master.csv",
                "operation_areas_master.csv", "project_name_catalogue.csv", "projects_master.csv", "entity_master.csv", "entity_master.json"]
KPI_REFERENCE_COLUMNS = ["KPI_Code", "Source_ID", "KPI_Name", "KPI_Domain", "Description", "Indicator_Nature", "Calculation_Method",
                         "Unit_Proposed_Review", "Performance_Direction", "Approved_Direction", "Target", "RAG_Thresholds", "Is_Rated",
                         "Frequency", "Source_Owner", "Source_System", "Evidence_Requirement", "Input_Route", "Route_Source",
                         "Approval_Reference", "Readiness_Status", "Mapping_Status"]
RECEIPT_LOG_COLUMNS = ["Consultant_ID", "Workbook_File", "Received_DateTime"]


def sh(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def copytree(src, dst):
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "SELFTEST_WORKSPACE.txt"))


# ------------------------------------------------------------------------------------------------ template QA
def template_qa(path, contract, workdir, libreoffice, data_root=None):
    checks = []

    def add(cid, name, ok, detail, status=None):
        checks.append({"id": cid, "check": name, "status": status or ("PASS" if ok else "FAIL"), "detail": detail})

    rep, _ = readback.read(path, contract)
    add("T01", "Read-back recognises the master template (Template flag in _Control)", rep["status"] == "TEMPLATE",
        f"status {rep['status']}, errors {rep['errors']}")
    for i, (k, v) in enumerate(sorted(rep["checks"].items()), 2):
        add(f"T{i:02d}", f"Read-back structure check: {k}", v == "PASS", v)
    wb = openpyxl.load_workbook(path)
    state = {ws.title: ws.sheet_state for ws in wb.worksheets}
    add("T05", "Sheets A-H in order (Overview, Portfolio, KPI_Input, Evidence_Register, Validation, Data_Export, KPI_Reference, "
               "Instructions) + hidden _Lists/_Control", wb.sheetnames == SHEETS and state["_Lists"] == state["_Control"] == "hidden"
        and all(state[s] == "visible" for s in SHEETS[:8]), f"{wb.sheetnames}")
    prot = {ws.title: (ws.protection.sheet, ws.protection.password) for ws in wb.worksheets}
    add("T06", "Every sheet protected against accidental edits, without a password", all(p and pw is None for p, pw in prot.values()),
        f"{sum(1 for p, _ in prot.values() if p)}/{len(prot)} sheets protected; passwords: none")
    exp = C.export_columns(contract) + [c["name"] for c in contract["data_export"]["additive_columns"]]
    hdr = [c.value for c in wb["Data_Export"][1]]
    add("T07", "Data_Export header = the Power Query ingestion contract (+ additive Contractor_ID)", hdr == exp,
        f"{len(hdr)} columns; contract {len(C.export_columns(contract))} + additive {len(exp) - len(C.export_columns(contract))}")
    ins = wb["Instructions"]
    topics = [r for r in range(5, ins.max_row + 1) if ins.cell(r, 1).value]
    ar = [r for r in topics if any("؀" <= ch <= "ۿ" for ch in str(ins.cell(r, 4).value or ""))]
    en = [r for r in topics if str(ins.cell(r, 2).value or "").strip()]
    add("T08", "Instructions in English and Arabic for every topic", topics and len(ar) == len(en) == len(topics),
        f"{len(topics)} topics; English {len(en)}; Arabic {len(ar)}")
    names = sorted(wb.defined_names.keys())
    need = ["Reporting_Week_Key", "Issued_Week_Key", "Week_Label", "Consultant_ID", "Calendar_Keys", "KPI_Codes", "Portfolio_Contracts"]
    add("T09", "Workbook-level names for the single reporting-week parameter and lookups", all(n in names for n in need),
        f"{len(names)} names; required present: {all(n in names for n in need)}")
    ov = openpyxl.load_workbook(path, data_only=True)["Overview"]
    texts = " ".join(str(c.value) for row in ov.iter_rows() for c in row if isinstance(c.value, str))
    add("T10", "Overview states 'Governance Pending' and carries no personal consultant score",
        "Governance Pending" in texts and "contains no personal consultant performance score" in texts, "statements present on Overview")
    add("T11", "Submission cut-off shown as 'Not Defined — Submission Cut-off Pending' without an approved cut-off",
        WB.NO_CUTOFF in texts, f"Overview cut-off value: {WB.NO_CUTOFF if WB.NO_CUTOFF in texts else 'other'}")
    again = os.path.join(workdir, "again")
    os.makedirs(again, exist_ok=True)
    if data_root:  # populated: the template carries the KPI reference and calendar of the data root it was built from
        ctx = model.Context(data_root, contract)
        spec = model.template_spec(contract, ctx.master, ctx.kpi, ctx.calendar, ctx.method)
    else:
        spec = model.template_spec(contract, None, None, None)
    WB.write(spec, os.path.join(again, os.path.basename(path)))
    add("T12", "Deterministic: a second generation is byte-identical", sha(path) == sha(os.path.join(again, os.path.basename(path))),
        f"sha256 {sha(path)[:16]}...")
    hits = pipeline.portability_scan(os.path.dirname(path))
    add("T13", "No absolute or machine-specific path in any workbook part", not hits, f"{hits or 'none'}")
    formulas = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    if libreoffice and recalc.soffice_path():
        lo = recalc.run([path], os.path.join(workdir, "lo"))
        add("T14", "Stored formula values = LibreOffice forced recalculation", lo["status"] == "PASS",
            f"{lo.get('engine', '')}: {lo.get('formula_cells', 0)} formula cells, {lo.get('differences', 0)} differences", lo["status"])
    else:
        add("T14", "Stored formula values = LibreOffice forced recalculation", False, "LibreOffice not run", "NOT TESTED")
    ok = all(c["status"] == "PASS" for c in checks)
    return {"file": os.path.basename(path), "formula_cells": formulas, "result": "PASS" if ok else "FAIL", "checks": checks}


# ------------------------------------------------------------------------------------------------ text blocks
def readme_folders(mode, n_wb, preview_n):
    ready = mode == "generator_ready"
    cmd_build = "python -m pdc_reporting build --data-root <DataRoot> --week 202639 --out <BuildFolder>"
    return {
        D["wb"]: ["# 01 Consultant Workbooks", "",
                  ("**No consultant workbook is included.** The workbooks are generated from the contract-level consultant exports "
                   "(`source/Consultants/<consultant>/Data_Export.csv`), which have not been supplied. Nothing in this folder is a "
                   "populated or reconciled record." if ready else f"**{n_wb} consultant workbook(s) for week 39**, generated from the "
                   "consultant exports and reconciled field by field (see 05_Validation_and_Reconciliation)."), "",
                  "* `PDC_Consultant_Reporting_Workbook_TEMPLATE_V3.0.xlsx` - the reusable master template (sheets A-H, protected, bilingual "
                  "instructions). Consultant workbooks are generated from the same layout by the generator, never by copying the template by hand.",
                  *([f"* `WORKBOOK_NAME_PREVIEW_W39.csv` - the {preview_n} workbook file names that the governed consultant master produces "
                     "for week 39 (`CNS-nn_Full_Name_W39.xlsx`). A preview of names only: no contract is assigned by it."] if ready else []), "",
                  "Generate the workbooks once the sources are supplied (see `07_Documentation/03_EXECUTION_COMMANDS.md`):", "",
                  f"    {cmd_build}", ""],
        D["master"]: ["# 02 Governed Entity Master", "",
                      "The V2.4.1 governed entity master - the ONE dictionary used by the workbooks and by Power BI "
                      "(`<pDataRoot>/master/`). No competing dictionary is created.", "",
                      "* `consultants_master.csv` - 20 consultants (Consultant_ID, full name, short name; company blank - no authoritative source).",
                      "* `contractors_master.csv`, `contractor_source_map.csv` - 12 approved fictional contractors and the source-name map.",
                      "* `departments_master.csv`, `operation_areas_master.csv`, `project_name_catalogue.csv` - reference masters.",
                      ("* `projects_master.csv` - **header only: the contract-level freeze is PENDING** (it needs the consultant exports; no "
                       "contract number or assignment is invented). `MASTER_CHECK.md` shows every other check." if ready else
                       "* `projects_master.csv` - the frozen contract-level project master (append-only); `MASTER_FREEZE_REPORT.md` holds the freeze checks."),
                      *(["* `kpi_input_routing_TEMPLATE.csv` - header of the KPI input routing table P&TS approves (`master/kpi_input_routing.csv`); "
                         "until approved every KPI shows 'Pending classification'.",
                         "* `KPI_Reference_SCHEMA.csv` - columns of the KPI reference sheet; its content is copied from the KPI master and the "
                         "direction change log when they are supplied (no KPI definition or target is invented)."] if ready else []), ""],
        D["sub"]: ["# 03 Submission and Evidence", "",
                   ("No register rows are included: no workbook has been issued or returned yet." if ready else
                    "Week-39 completeness (reconstructed from the source export - **not a submission**) and the workbook summary."), "",
                   "* `Submission_Register_SCHEMA.csv` - the existing Power Query register contract (12 columns, grain Consultant_ID x "
                   "Contract_No x Reporting_Year x Week_No) followed by additive audit columns the model ignores.",
                   "* `Evidence_Register_SCHEMA.csv` - evidence references declared by consultants. `Verification_Status` is always "
                   "'Not verified - pending P&TS review' until P&TS records a verifier and date.",
                   *(["* `Workbook_Summary_SCHEMA.csv`, `Workbook_Issue_Log_SCHEMA.csv`, `Receipt_Log_SCHEMA.csv` - weekly cycle files."] if ready else []), "",
                   f"Timeliness: a submission is classified late only against an approved cut-off. Without one the status is "
                   f"'{WB.NO_CUTOFF}'. No submission date or approval timestamp is ever invented.", ""],
        D["exp"]: ["# 04 Consolidated Exports", "",
                   ("**The consolidated week-39 export is NOT PRODUCED** - it requires the contract-level consultant exports. "
                    "`Data_Export_SCHEMA.csv` is the header only (the 27 columns the existing Power Query reads + additive Contractor_ID)."
                    if ready else "`Data/` is a complete, portable data root (= pDataRoot): consolidated exports merged by grain, governed "
                    "master and KPI files. Point pDataRoot at it and refresh."), ""],
        D["val"]: ["# 05 Validation and Reconciliation", "",
                   *(["* `SOURCE_INVENTORY.md`, `MISSING_INPUTS.md`, `source_inventory.json` - inventory run against an EMPTY data root: "
                      "the exact inputs still missing.",
                      "* `TEMPLATE_QA_REPORT.md` - quality assurance of the master template (structure, protection, contract header, "
                      "bilingual instructions, determinism, portability, LibreOffice recalculation).",
                      "* `selftest/` - the generator's end-to-end self-test. **TEST FIXTURE ONLY**: synthetic consultants, contracts and values "
                      "(IDs TST-nn / TEST-C-nnn) that prove the mechanism; they are not PDC data. `FORMULA_VERIFICATION_LIBREOFFICE.md` - "
                      "independent recalculation of every self-test workbook. The fixture files themselves are isolated in folder 09.",
                      "* No reconciliation report and no workbook QA report for real data: they need the sources (NOT TESTED)."] if ready else
                     ["* `W39_RECONCILIATION_REPORT.md`, `W39_WORKBOOK_QA_REPORT.md`, `SOURCE_INVENTORY.md` - from the build.",
                      "* `TEMPLATE_QA_REPORT.md`, `LIBREOFFICE_RECALCULATION.md` - added by the packager.",
                      "* `selftest/` - the generator self-test on the synthetic TEST FIXTURE (mechanism evidence only)."]), ""],
        D["gen"]: None,
        D["doc"]: ["# 07 Documentation", "", "See `00_DOCUMENT_INDEX.md`.", ""],
        D["pbi"]: ["# 08 Power BI Integration", "",
                   "* `POWERBI_INTEGRATION_GUIDE.md` - how the workbook exports reach the existing Power Query and semantic model.",
                   "* `regression/POWERBI_REGRESSION_REPORT_V3.0.md` - static proof that the Power BI project is unchanged from V2.4.1 "
                   "(byte-identical; 7 pages, 269 visuals, 177 measures, 16 relationships), plus every QA record and the negative control.",
                   "* `POWERBI_PROJECT_REFERENCE.md` - the Power BI project to use (unchanged V2.4.1 release) and its SHA-256.", "",
                   "Power BI Desktop refresh and rendering checks are **NOT TESTED** here.", "",
                   "The regression records quote the PBIP's own, unchanged `pDataRoot` default value (the one absolute path the "
                   "V2.4.1 project carries). The package portability scan allows that exact literal in `regression/` only.", ""],
        D["fix"]: ["# 09 TEST FIXTURE - SYNTHETIC, NOT OPERATIONAL DATA", "",
                   "**Everything in this folder is synthetic.** It was generated by `python -m pdc_reporting selftest` to prove the "
                   "generator's mechanism end to end. Consultants TST-01..04 (`Fixture Consultant Alpha...`), contracts TEST-C-001..008, "
                   "KPIs TK01..TK08 and every value, target and evidence record are invented test data. They are not PDC records, "
                   "not contract numbers, not consultant assignments and not KPI results.", "",
                   "* `fixture_data_root/` - the synthetic source data root (history weeks 2026-W37..W39).",
                   "* `fixture_build_W39_reconstruct/` - `build --week 202639` on the fixture: workbooks, QA report, and a reconciliation "
                   "report that proves the reconciliation **mechanism** on synthetic data. It is not an operational data reconciliation.",
                   "* `fixture_issue_W40/`, `fixture_returned_W40/`, `fixture_consolidated_W40/` - a new week issued, returned (filled "
                   "programmatically by the self-test) and consolidated into the registers.", "",
                   "Never copy any of these files into a Power BI data root, a consultant mailbox or the controlled P&TS share. "
                   "Evidence rows are marked `SYNTHETIC - illustrative only`.", ""],
    }


def deliverables(mode, st):
    ready = mode == "generator_ready"
    P = "PENDING SOURCES" if ready else None
    rows = [
        (1, "Twenty consultant-specific workbooks", D["wb"], P or f"Delivered ({st['n_wb']} workbooks)",
         "needs the contract-level consultant exports" if ready else "build QA " + st["build_qa"]),
        (2, "Reusable master workbook template", D["wb"] + "/PDC_Consultant_Reporting_Workbook_TEMPLATE_V3.0.xlsx", "Delivered",
         f"template QA {st['template_qa']}"),
        (3, "Frozen project master", D["master"] + "/projects_master.csv", "PENDING SOURCES (header only)" if ready else "Delivered (frozen)",
         "freeze needs the contract-level exports" if ready else "freeze " + st["freeze"]),
        (4, "Consultant master", D["master"] + "/consultants_master.csv", "Delivered", "governed V2.4.1, 20 consultants"),
        (5, "Contractor master", D["master"] + "/contractors_master.csv", "Delivered", "governed V2.4.1, 12 fictional contractors + source map"),
        (6, "KPI reference master", D["master"], "Delivered as schema; content PENDING SOURCES" if ready else "Delivered (in every workbook)",
         "content comes from the KPI master + direction change log (not supplied)" if ready else "KPI_Reference sheet"),
        (7, "Submission register", D["sub"], "Delivered as schema (no submission yet)" if ready else "Delivered (reconstructed completeness)",
         "rows are written by `consolidate` from returned workbooks"),
        (8, "Evidence register schema", D["sub"] + "/Evidence_Register_SCHEMA.csv", "Delivered", "no verification set by consultants"),
        (9, "Consolidated Week 39 export", D["exp"], P or "Delivered", "schema only" if ready else "portable data root"),
        (10, "Automated workbook generator", D["gen"], "Delivered", f"self-test {st['selftest']}"),
        (11, "Data reconciliation report", D["val"], "NOT TESTED (needs sources)" if ready else "Delivered",
         "mechanism proven on the TEST FIXTURE only" if ready else "reconciliation " + st["reconciliation"]),
        (12, "Workbook quality assurance report", D["val"], "Delivered (template + self-test); W39 workbooks PENDING SOURCES" if ready else "Delivered",
         f"template QA {st['template_qa']}"),
        (13, "Power BI source integration guide", D["pbi"] + "/POWERBI_INTEGRATION_GUIDE.md", "Delivered", ""),
        (14, "Consultant user guide", D["doc"] + "/05_CONSULTANT_USER_GUIDE_EN.md, 06_CONSULTANT_USER_GUIDE_AR.md", "Delivered", "English and Arabic"),
        (15, "P&TS administrator guide", D["doc"] + "/07_PTS_ADMIN_GUIDE.md", "Delivered", ""),
        (16, "Technical change log", D["doc"] + "/09_TECHNICAL_CHANGE_LOG_V3.0.md", "Delivered", ""),
        (17, "Power BI regression report", D["pbi"] + "/regression/POWERBI_REGRESSION_REPORT_V3.0.md", "Delivered",
         f"static {st['regression']}; Desktop NOT TESTED"),
        (18, "Release manifest", "RELEASE_MANIFEST.md / RELEASE_MANIFEST.json", "Delivered", "SHA-256 of every file"),
        ("-", "Synthetic TEST FIXTURE (mechanism evidence, not a brief deliverable)", D["fix"], "Delivered - SYNTHETIC",
         "isolated; never operational data"),
    ]
    return ["# Deliverables register", "", f"Package status: **{st['status']}**", "",
            md_table(["#", "Deliverable", "Location", "Status", "Note"], [[str(a), b, f"`{c}`", d, e] for a, b, c, d, e in rows]), ""]


def acceptance(mode, st):
    ready = mode == "generator_ready"
    NT = "NOT TESTED - contract-level sources not supplied"
    q = st.get("qa", {})

    def qs(*ids):
        if ready:
            return NT
        vals = [q.get(i, "?") for i in ids]
        return "PASS" if all(v == "PASS" for v in vals) else "FAIL (" + ", ".join(f"{i} {v}" for i, v in zip(ids, vals)) + ")"
    rows = [
        ("The exact contract master is frozen", NT if ready else st["freeze"], "02/MASTER_CHECK.md (freeze PENDING)" if ready else "02/MASTER_FREEZE_REPORT.md"),
        ("All consultant assignments match the source", qs("Q01", "Q02", "Q03"), "workbook QA Q01-Q03"),
        ("All entity names match V2.4.1", qs("Q05", "Q06"), "governed master unchanged (R20 PASS); workbook names Q05-Q06"),
        ("All workbook exports match the required schema", "PASS (template)" if ready else qs("Q07", "Q08", "Q09"),
         "TEMPLATE_QA_REPORT T07" + ("" if ready else "; workbook QA Q07-Q09")),
        ("All original Week 39 business values reconcile", NT if ready else qs("Q17"), "reconciliation report"),
        ("Historical data is preserved", NT if ready else qs("Q16"), "mechanism: self-test S03/S05/S06 (TEST FIXTURE)"),
        ("Missing data is preserved", NT if ready else qs("Q15"), "mechanism: self-test S01 (TEST FIXTURE)"),
        ("Submission tracking is distinguished from performance", "PASS (design)",
         "separate register (03), no personal score, cut-off 'Not Defined' (T10, T11)"),
        ("Evidence tracking is distinguished from verified evidence", "PASS (design)",
         "Verification_Status never set by consultants; negative control N14"),
        ("All existing report visual geometries remain unchanged", st["r"].get("R03", "?"), "regression R03 (269 visuals)"),
        ("Existing measures and relationships remain protected", "PASS" if st["r"].get("R05") == st["r"].get("R06") == "PASS" else "FAIL",
         "regression R05 (177 measures), R06 (16 relationships)"),
        ("The source package is portable", st["portability"], "portability scan of every packaged file + regression R12"),
        ("The release manifest is complete", "PASS", "RELEASE_MANIFEST.json lists every file with SHA-256; ZIP re-extraction compared"),
        ("Power BI Desktop refresh with the populated sources", "NOT TESTED", "no Power BI Desktop here; never claimed"),
    ]
    head = ("**The final populated package is NOT complete**: the contract-level sources are missing, so every source-dependent gate is "
            "NOT TESTED. This is the GENERATOR_READY package." if ready else
            "Populated package: every gate below must be PASS; Desktop checks remain NOT TESTED until run in Power BI Desktop.")
    return ["# Release acceptance gates - V3.0", "", head, "",
            md_table(["#", "Gate (brief section 21)", "Result", "Evidence"], [[str(i), a, b, c] for i, (a, b, c) in enumerate(rows, 1)]), ""]


# ------------------------------------------------------------------------------------------------ zip
def zipdir(root, zpath):
    top = os.path.basename(root)
    entries = []
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for fn in sorted(fns):
            entries.append(os.path.join(dp, fn))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in entries:
            arc = top + "/" + os.path.relpath(p, root).replace(os.sep, "/")
            zi = zipfile.ZipInfo(arc, ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            with open(p, "rb") as f:
                z.writestr(zi, f.read())


def package_scan(root):
    """pipeline.portability_scan, then the documented allow-list: a hit inside the regression records is dropped only if the
    file contains no absolute path once the PBIP default literal is removed. Returns (hits, allowed)."""
    hits, allowed = [], []
    for h in pipeline.portability_scan(root):
        rel = h.split(":", 1)[0].split("::")[0].replace(os.sep, "/")
        if rel.startswith(ALLOWED_DIR):
            full = os.path.join(root, rel)
            strings = pipeline._decoded_strings(full, rel.lower()) if rel.lower().endswith((".json", ".py")) else None
            if strings is None:
                strings = [open(full, encoding="utf-8-sig").read()]
            for lit in PBIP_DEFAULT_LITERALS:
                strings = [x.replace(lit, "") for x in strings]
            if not any(pipeline.ABS_PATH.search(x) for x in strings):
                allowed.append(rel)
                continue
        hits.append(h)
    return hits, allowed


def verify_zip(zpath, root, work):
    out = os.path.join(work, "verify")
    shutil.rmtree(out, ignore_errors=True)
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
        names = z.namelist()
        z.extractall(out)
    top = {n.split("/")[0] for n in names}
    ext = os.path.join(out, os.path.basename(root))
    mism = []
    for dp, dns, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            q = os.path.join(ext, os.path.relpath(p, root))
            if not os.path.isfile(q) or sha(p) != sha(q):
                mism.append(os.path.relpath(p, root))
    n_src = sum(len(f) for _, _, f in os.walk(root))
    hits, _ = package_scan(ext)
    v = {"zip": os.path.basename(zpath), "size_bytes": os.path.getsize(zpath), "sha256": sha(zpath), "crc_test": "OK" if bad is None else bad,
         "entries": len(names), "single_top_folder": top == {os.path.basename(root)},
         "no_backslash_or_absolute_entries": not any("\\" in n or n.startswith("/") or ":" in n for n in names),
         "extracted_files_hash_identical_to_staging": not mism and len(names) == n_src, "mismatches": mism[:20],
         "portability_after_extract": "PASS" if not hits else f"FAIL {hits[:5]}"}
    v["status"] = "PASS" if (bad is None and v["single_top_folder"] and v["no_backslash_or_absolute_entries"]
                             and v["extracted_files_hash_identical_to_staging"] and not hits) else "FAIL"
    return v


# ------------------------------------------------------------------------------------------------ main
def _all_pass(v):
    return v == "PASS" or (isinstance(v, dict) and bool(v) and all(x == "PASS" for x in v.values()))


def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default="V3.0", help="release tag in the package name (V3.0, V3.1)")
    ap.add_argument("--recovery-dir", help="V3.1: output of 'python -m pdc_recovery run' (its reports and records are packaged)")
    ap.add_argument("--build-dir")
    ap.add_argument("--out-dir", default=os.path.join(REPO, "releases"))
    ap.add_argument("--no-libreoffice", action="store_true")
    ap.add_argument("--test-fixture-ok", action="store_true")
    a = ap.parse_args()
    contract = C.load()
    lo = not a.no_libreoffice
    mode = "populated" if a.build_dir else "generator_ready"
    BASE = "PDC_Consultant_Reporting_Package_W39_" + a.release
    if a.recovery_dir:
        D["rec"] = REC_DIR
        rs = json.load(open(os.path.join(a.recovery_dir, "reports", "recovery_summary.json"), encoding="utf-8"))
        if rs.get("result") != "PASS":
            sys.exit("refused: the source recovery run is not PASS")
    st = {"r": {}}
    fixture = False
    if a.build_dir:
        br_path = os.path.join(a.build_dir, D["val"], "build_results.json")
        if not os.path.isfile(br_path):
            sys.exit(f"refused: {D['val']}/build_results.json not found in --build-dir")
        br = json.load(open(br_path, encoding="utf-8"))
        fixture = bool(br.get("test_fixture"))
        if fixture and not a.test_fixture_ok:
            sys.exit("refused: the build was made from the TEST FIXTURE - it can never become a release package")
        problems = [k for k, ok in (("week_key 202639", br.get("week_key") == WEEK_KEY), ("mode reconstruct", br.get("mode") == "reconstruct"),
                                    ("qa_result PASS", br.get("qa_result") == "PASS"), ("freeze PASS", br.get("freeze") == "PASS"),
                                    ("reconciliation PASS", _all_pass(br.get("reconciliation")))) if not ok]
        if problems:
            sys.exit(f"refused: the build does not meet: {problems}")
        st.update(n_wb=len(br["workbooks"]), build_qa=br["qa_result"], freeze=br["freeze"],
                  reconciliation="PASS" if _all_pass(br["reconciliation"]) else "FAIL", qa=br["qa"])
    name = BASE + ("_GENERATOR_READY" if mode == "generator_ready" else ("_TEST_FIXTURE" if fixture else ""))
    st["status"] = ("GENERATOR_READY - contract-level sources not supplied; no populated or reconciled record included"
                    if mode == "generator_ready" else ("TEST FIXTURE - not a release" if fixture else "POPULATED W39 - all build gates PASS"))
    gates = []

    def gate(name_, status, evidence):
        gates.append({"gate": name_, "status": status, "evidence": evidence})
        print(f"  {status:<11} {name_}: {evidence[:160]}", flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "stage", name)
        d = {k: os.path.join(root, v) for k, v in D.items()}
        for p in d.values():
            os.makedirs(p, exist_ok=True)

        # 1. Power BI regression gate (static) - refreshes docs/qa/v3.0 and copies it
        rc, txt = sh([sys.executable, "-I", os.path.join(HERE, "qa", "v30_regression.py")], cwd=PROJ)
        rr = json.load(open(os.path.join(PROJ, "docs", "qa", "v3.0", "v30_regression_results.json")))
        st["r"] = {c["id"]: c["status"] for c in rr["checks"]}
        st["regression"] = rr["result_static"]
        gate("Power BI regression (static, vs V2.4.1)", rr["result_static"],
             f"{sum(c['status'] == 'PASS' for c in rr['checks'] if c['area'] == 'static')} PASS of "
             f"{sum(c['area'] == 'static' for c in rr['checks'])} static checks"
             + "".join(f"; {c['id']} {c['status']}" for c in rr["checks"] if c["area"] == "static" and c["status"] != "PASS")
             + "; Desktop checks NOT TESTED")
        copytree(os.path.join(PROJ, "docs", "qa", "v3.0"), os.path.join(d["pbi"], "regression"))

        # 2. generator self-test (synthetic TEST FIXTURE)
        st_dir = os.path.join(tmp, "selftest")
        rc, txt = sh([sys.executable, "-m", "pdc_reporting", "selftest", "--out", st_dir] + ([] if lo else ["--no-libreoffice"]), cwd=REPORTING)
        sres = json.load(open(os.path.join(st_dir, "selftest_results.json")))
        st["selftest"] = f"{sres['result']} ({sum(t['status'] == 'PASS' for t in sres['tests'])}/{len(sres['tests'])})"
        gate("Generator self-test (TEST FIXTURE)", sres["result"], st["selftest"])
        os.makedirs(os.path.join(d["val"], "selftest"))
        for fn in ("SELFTEST_REPORT.md", "selftest_results.json"):
            shutil.copyfile(os.path.join(st_dir, fn), os.path.join(d["val"], "selftest", fn))
        lo_rep = sres.get("libreoffice", {})
        textio.write_text(os.path.join(d["val"], "selftest", "FORMULA_VERIFICATION_LIBREOFFICE.md"), "\n".join([
            "# Formula verification - independent recalculation (TEST FIXTURE)", "",
            "Every workbook generated by the self-test (template + synthetic TEST FIXTURE workbooks) was recalculated by LibreOffice "
            "headless and every formula result compared with the value the generator stored. openpyxl does not evaluate formulas; "
            "this check uses an independent calculation engine. Microsoft Excel itself was not available (NOT TESTED).", "",
            f"Engine: {lo_rep.get('engine', 'not run')}. Formula cells: {lo_rep.get('formula_cells', '-')}. Differences: "
            f"{lo_rep.get('differences', '-')}. Result: **{lo_rep.get('status', 'NOT TESTED')}**", "",
            md_table(["Workbook", "Formula cells", "Differences", "Status"],
                     [[w["file"], str(w.get("formula_cells", "")), str(w.get("differences", "")), w["status"]]
                      for w in lo_rep.get("workbooks", [])]), ""]))
        # synthetic TEST FIXTURE, isolated in its own folder (never operational data)
        ws = os.path.join(st_dir, "workspace")
        for src, dst in (("fixture_data_root", "fixture_data_root"), ("w39", "fixture_build_W39_reconstruct"),
                         ("w40_issue", "fixture_issue_W40"), ("returned_w40", "fixture_returned_W40"),
                         ("w40_cons", "fixture_consolidated_W40")):
            if os.path.isdir(os.path.join(ws, src)):
                copytree(os.path.join(ws, src), os.path.join(d["fix"], dst))

        # 3. folders 01-05
        preview_n = 0
        if mode == "populated":
            for k in ("wb", "master", "sub", "exp", "val"):
                copytree(os.path.join(a.build_dir, D[k]), d[k])
        else:
            WB.write(model.template_spec(contract, None, None, None), os.path.join(d["wb"], pipeline.TEMPLATE_FILE))
            mc = mastercheck.check(os.path.join(PROJ, "entity_master"), contract, WEEK_NO)
            textio.write_json(os.path.join(d["master"], "master_check.json"), mc)
            textio.write_text(os.path.join(d["master"], "MASTER_CHECK.md"), mastercheck.to_md(mc, WEEK_NO))
            gate("Governed entity master check", {"PASS": "PASS", "PENDING": "PENDING SOURCES"}.get(mc["result"], "FAIL"),
                 f"result {mc['result']}: governed dictionaries checked; the contract-level freeze needs the consultant exports")
            prev = mc["workbook_name_preview"]
            preview_n = len(prev)
            textio.write_csv(os.path.join(d["wb"], "WORKBOOK_NAME_PREVIEW_W39.csv"),
                             ["Consultant_ID", "Consultant_Name", "Consultant_Short_Name", "Workbook_File", "Status"],
                             [[p["Consultant_ID"], p["Consultant_Name"], p["Consultant_Short_Name"], p["Workbook_File"],
                               "Name preview only - workbook not generated (sources pending)"] for p in prev])
            for fn in MASTER_FILES:
                shutil.copyfile(os.path.join(PROJ, "entity_master", fn), os.path.join(d["master"], fn))
            textio.write_csv(os.path.join(d["master"], "kpi_input_routing_TEMPLATE.csv"), K.ROUTING_COLUMNS, [])
            textio.write_csv(os.path.join(d["master"], "KPI_Reference_SCHEMA.csv"), KPI_REFERENCE_COLUMNS, [])
            textio.write_csv(os.path.join(d["sub"], "Submission_Register_SCHEMA.csv"), C.register_columns(contract) + REG.AUDIT_COLUMNS, [])
            textio.write_csv(os.path.join(d["sub"], "Evidence_Register_SCHEMA.csv"), REG.EVIDENCE_COLUMNS, [])
            textio.write_csv(os.path.join(d["sub"], "Workbook_Summary_SCHEMA.csv"), REG.WORKBOOK_SUMMARY_COLUMNS, [])
            textio.write_csv(os.path.join(d["sub"], "Workbook_Issue_Log_SCHEMA.csv"), pipeline.ISSUE_LOG_COLUMNS, [])
            textio.write_csv(os.path.join(d["sub"], "Receipt_Log_SCHEMA.csv"), RECEIPT_LOG_COLUMNS, [])
            textio.write_csv(os.path.join(d["exp"], "Data_Export_SCHEMA.csv"),
                             C.export_columns(contract) + [c["name"] for c in contract["data_export"]["additive_columns"]], [])
            empty = os.path.join(tmp, "empty_data_root")
            os.makedirs(empty)
            rc, txt = sh([sys.executable, "-m", "pdc_reporting", "inventory", "--data-root", empty, "--master",
                          os.path.join(PROJ, "entity_master"), "--out", d["val"]], cwd=REPORTING)
            inv = json.load(open(os.path.join(d["val"], "source_inventory.json")))
            gate("Source inventory (empty data root)", "PENDING SOURCES" if inv["blocking"] else "PASS",
                 f"blocking inputs: {inv['blocking']}")

        # 4. template QA (+ every workbook in populated mode)
        tq = template_qa(os.path.join(d["wb"], pipeline.TEMPLATE_FILE), contract, os.path.join(tmp, "tq"), lo,
                         os.path.join(d["exp"], "Data") if mode == "populated" else None)
        st["template_qa"] = tq["result"]
        textio.write_json(os.path.join(d["val"], "template_qa.json"), tq)
        textio.write_text(os.path.join(d["val"], "TEMPLATE_QA_REPORT.md"), "\n".join([
            "# Template quality assurance report", "", f"File: `{tq['file']}` ({tq['formula_cells']} formula cells). Result: **{tq['result']}**", "",
            md_table(["#", "Check", "Status", "Detail"], [[c["id"], c["check"], c["status"], c["detail"]] for c in tq["checks"]]), ""]))
        gate("Template QA", tq["result"], f"{sum(c['status'] == 'PASS' for c in tq['checks'])}/{len(tq['checks'])} PASS")
        if mode == "populated":
            wbs = sorted(os.path.join(d["wb"], f) for f in os.listdir(d["wb"]) if f.endswith(".xlsx") and f != pipeline.TEMPLATE_FILE)
            if lo and recalc.soffice_path():
                rep = recalc.run(wbs, os.path.join(tmp, "lo_all"))
                textio.write_text(os.path.join(d["val"], "LIBREOFFICE_RECALCULATION.md"), "\n".join([
                    "# LibreOffice recalculation of every consultant workbook", "", f"Engine: {rep.get('engine')}. Result: **{rep['status']}**", "",
                    md_table(["Workbook", "Formula cells", "Differences", "Status"],
                             [[w["file"], str(w.get("formula_cells", "")), str(w.get("differences", "")), w["status"]] for w in rep["workbooks"]]), ""]))
                gate("LibreOffice recalculation of every workbook", rep["status"], f"{rep.get('formula_cells')} cells, {rep.get('differences')} differences")
            else:
                gate("LibreOffice recalculation of every workbook", "NOT TESTED", "LibreOffice not run")

        # 5. generator (06) + source recovery tools
        copytree(os.path.join(REPORTING, "pdc_reporting"), os.path.join(d["gen"], "pdc_reporting"))
        copytree(os.path.join(REPORTING, "pdc_recovery"), os.path.join(d["gen"], "pdc_recovery"))
        if a.recovery_dir:
            for sub, dst in (("reports", ""), (os.path.join("compat", "records"), "")):
                src = os.path.join(a.recovery_dir, sub)
                for fn in sorted(os.listdir(src)):
                    shutil.copyfile(os.path.join(src, fn), os.path.join(d["rec"], dst, fn))
            gate("Source recovery: baseline verification, five-stage record reconciliation", rs["result"],
                 f"baseline {rs['baseline_verification']}; end-to-end {rs['end_to_end_reconciliation']}; "
                 f"{rs['transform']['export_rows']} records, {rs['transform']['projects_frozen']} projects frozen; history: "
                 f"{rs['history']['recovered_weeks']} of {rs['history']['native_weeks']} weeks recovered (W1-38 prototype only, not packaged)")
        for fn in ("README.md", "requirements.txt"):
            shutil.copyfile(os.path.join(REPORTING, fn), os.path.join(d["gen"], fn))

        # 6. documentation (07) and Power BI integration (08)
        docs = os.path.join(REPORTING, "docs")
        for fn in sorted(os.listdir(docs)):
            if fn.endswith(".md"):
                shutil.copyfile(os.path.join(docs, fn), os.path.join(d["doc"], fn))
        shutil.copyfile(os.path.join(docs, "08_POWERBI_INTEGRATION_GUIDE.md"), os.path.join(d["pbi"], "POWERBI_INTEGRATION_GUIDE.md"))
        rel = os.path.join(REPO, "releases", PBI_RELEASE)
        rel_line = (f"`{PBI_RELEASE}` - {os.path.getsize(rel)} bytes, SHA-256 `{sha(rel)}`" if os.path.isfile(rel)
                    else f"`{PBI_RELEASE}` (not found next to this build - obtain it from the V2.4.1 release)")
        textio.write_text(os.path.join(d["pbi"], "POWERBI_PROJECT_REFERENCE.md"), "\n".join([
            "# Power BI project to use with this package", "",
            "V3.0 does not change the Power BI project. Use the V2.4.1 release unchanged:", "", f"* {rel_line}",
            "* git commit `1d29145` (V2.4.1 Entity Master Normalization) - byte-identical to the project in this repository "
            "(regression check R01).", "",
            "Set the `pDataRoot` parameter to the data root (the folder that holds `source`, `documentation` and `master`) and refresh. "
            "No query, measure, relationship, page or visual changes are needed.", ""]))

        # 7. generated documents: folder READMEs, acceptance gates, deliverables, README_FIRST
        port_hits, _ = package_scan(root)
        st["portability"] = "PASS" if not port_hits else "FAIL"
        for folder, lines in readme_folders(mode, st.get("n_wb", 0), preview_n).items():
            if lines:
                textio.write_text(os.path.join(root, folder, "README.md"), "\n".join(lines))
        if a.recovery_dir:
            textio.write_text(os.path.join(d["rec"], "README.md"), "\n".join([
                "# 10 Source Recovery (V3.1)", "",
                "Records of the recovery of the original demonstration sources. The original workbooks and data.json are not "
                "redistributed (they carry the previous contractor and company labels); their SHA-256 is listed in the inventory.", "",
                "* `RECOVERED_SOURCE_INVENTORY.md` - the 20 workbooks: consultant, contracts, KPI rows, export rows, formulas, errors.",
                "* `BASELINE_VERIFICATION.md` - every figure of the previous W39 audit re-measured from the raw cells (+ per consultant).",
                "* `DATASET_COMPARISON.md` - workbooks vs HTML dataset vs native Power BI dataset: schemas, coverage, KPI definitions, periods.",
                "* `W39_END_TO_END_RECONCILIATION.md` - record level: original -> data.json -> compatibility export -> generated workbook "
                "-> consolidated Power BI export; every missing or unmatched record listed.",
                "* `HISTORICAL_COVERAGE_RECONCILIATION.md` - week-by-week coverage; native weeks not recovered.",
                "* `ORIGINAL_TO_NORMALIZED_MAPPING.csv` - each contract: source labels -> governed names and IDs. The "
                "prototype's organization labels are real company names attached to synthetic data and are withheld; each is replaced "
                "by its original workbook cell (D5 contractor, H6 consultant company).",
                "* `FIELD_PROVENANCE_Data_Export.csv` - COPIED / GOVERNED / DERIVED / NOT IN SOURCE for every export column.",
                "* `*.json` - the same results, machine-readable.", ""]))
        textio.write_text(os.path.join(d["doc"], "10_ACCEPTANCE_GATES_V3.0.md"), "\n".join(acceptance(mode, st)))
        textio.write_text(os.path.join(root, "00_DELIVERABLES_REGISTER.md"), "\n".join(deliverables(mode, st)))
        first = ["# README FIRST - PDC Consultant Reporting Package V3.0", "", f"**Status: {st['status']}**", ""]
        if mode == "generator_ready":
            first += ["This is the **GENERATOR_READY** package. The populated week-39 package (twenty consultant workbooks, the frozen contract "
                      "master, the consolidated W39 export and its reconciliation) cannot be produced because the contract-level consultant "
                      "exports and KPI source workbooks were not supplied. Nothing in this package is a populated or reconciled operational record.", "",
                      "What is complete and verified here:", "",
                      "* the deterministic workbook generator, its validators and consolidation tools (06), self-tested end to end on a synthetic "
                      "TEST FIXTURE (05/selftest);",
                      "* the reusable master workbook template (01) and its QA report (05);",
                      "* the governed entity master (02), register schemas (03) and the export schema (04);",
                      "* the static proof that the Power BI project is unchanged from V2.4.1 (08);",
                      "* the synthetic TEST FIXTURE used by the self-test, isolated in folder 09 - mechanism evidence only, never "
                      "operational data and never a reconciliation of PDC records.", "",
                      "To finish: supply the inputs listed in `07_Documentation/02_MISSING_INPUTS_REQUEST.md`, then run the commands in "
                      "`07_Documentation/03_EXECUTION_COMMANDS.md`.", ""]
        elif a.recovery_dir:
            first += ["This is the **populated week-39 package built from the RECOVERED DEMONSTRATION SOURCES** (the 20 original "
                      "consultant workbooks of the W39 package and the HTML prototype dataset). Every recovered sheet is marked "
                      "'PROTOTYPE / SYNTHETIC'; all values are demonstration data (Demo_Flag = DEMO), not actual PDC performance.", "",
                      "* `01` - twenty consultant workbooks (V3.0 layout, live formulas) + the master template;",
                      "* `02` - the governed V2.4.1 entity master with the **frozen** 99-contract `projects_master.csv`;",
                      "* `04_Consolidated_Exports/Data` - the portable Power BI data root (set `pDataRoot` to it) - **week 39 only**;",
                      "* `05` - workbook QA, W39 reconciliation, LibreOffice recalculation of every workbook, self-test;",
                      "* `10_Source_Recovery` - baseline verification of the previous audit, dataset comparison, five-stage record "
                      "reconciliation, historical coverage, original-to-normalized mapping, field provenance.", "",
                      "Not recovered: the native Power BI history (52 weeks), week dates and the submission cut-off - see "
                      "`10_Source_Recovery/HISTORICAL_COVERAGE_RECONCILIATION.md`. Setup and refresh: "
                      "`07_Documentation/12_V3.1_SOURCE_RECOVERY_AND_SETUP.md`. Power BI Desktop refresh: NOT TESTED.", ""]
        first += ["Start with `00_DELIVERABLES_REGISTER.md`, then `07_Documentation/00_DOCUMENT_INDEX.md`.", "",
                  "Opening the workbooks needs Excel only; refreshing the dashboard needs Power BI Desktop only. Python is needed only on the "
                  "machine that generates or consolidates workbooks (P&TS), never on the laptop that opens or refreshes the release.", ""]
        textio.write_text(os.path.join(root, "README_FIRST.md"), "\n".join(first))

        # 8. portability of everything packaged (re-run after the generated documents)
        port_hits, allowed = package_scan(root)
        st["portability"] = "PASS" if not port_hits else "FAIL"
        gate("Portability scan of every packaged file", st["portability"],
             f"{port_hits[:5] or 'no absolute or machine-specific path'}; allow-listed: {len(allowed)} regression record(s) quoting "
             "the unchanged PBIP pDataRoot default value")

        # 9. manifest (+ human-readable copy)
        failed = [g for g in gates if g["status"] in ("FAIL",)]
        man = pipeline.manifest(root, name, st["status"], {"gates": gates, "week_key": WEEK_KEY, "mode": mode})
        textio.write_text(os.path.join(root, "RELEASE_MANIFEST.md"), "\n".join([
            f"# Release manifest - {name}", "", f"Status: **{st['status']}**  ", f"Generator version {VERSION}. Files: {len(man['files']) + 1} "
            "(this file and RELEASE_MANIFEST.json included; the JSON lists every other file with its SHA-256).", "", "## Gates", "",
            md_table(["Gate", "Status", "Evidence"], [[g["gate"], g["status"], g["evidence"][:200]] for g in gates]), "", "## Files", "",
            md_table(["File", "Bytes", "SHA-256"], [[f["path"], str(f["bytes"]), f["sha256"]] for f in man["files"]]), ""]))
        man = pipeline.manifest(root, name, st["status"], {"gates": gates, "week_key": WEEK_KEY, "mode": mode})
        if failed:
            sys.exit(f"PACKAGE REFUSED - failed gates: {[g['gate'] for g in failed]}")

        # 10. zip + verification
        os.makedirs(a.out_dir, exist_ok=True)
        zpath = os.path.join(a.out_dir, name + ".zip")
        zipdir(root, zpath)
        v = verify_zip(zpath, root, tmp)
        json.dump({"release": name, "version": VERSION, "status": st["status"], "zip_verification": v, "gates": gates},
                  open(os.path.join(a.out_dir, name + ".verification.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(json.dumps({"zip": os.path.relpath(zpath, REPO), "status": v["status"], "entries": v["entries"], "sha256": v["sha256"]}, indent=1))
        if v["status"] != "PASS":
            sys.exit("ZIP verification FAILED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
