"""Package PDC_HSSE_Executive_Control_Tower_V3.3.zip.

Usage: build_v33_package.py --v32-dir <extracted V3.2 package> [--out ../releases]
Refuses to package unless: docs/v3.3/GATES_V3.3.json all true, the visual QA gate passes now, and every copied data file /
workbook hashes to PROTECTED_DATA_FILES_V3.2.json. Portable: one top folder, relative entries, no machine paths (the PBIP
pDataRoot default placeholder is the only absolute literal allowed), extracted copy re-hashed.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
REPO = os.path.dirname(PROJ)
sys.path.insert(0, HERE)
import build_v30_package as B  # noqa: E402

NAME = "PDC_HSSE_Executive_Control_Tower_V3.3"
DOCS = os.path.join(PROJ, "docs", "v3.3")
TOOLS = ["design_system.py", "design_system_v33.py", "build_v33_layout.py", "build_v33_docs.py", "build_v33_package.py", "wireframe.py",
         "qa/textfit_v33.py", "qa/v33_inventory.py", "qa/v33_visual_qa.py", "qa/consultant_baseline.py", "qa/format_props_check.py",
         "qa/schema_validate.py"]
LAYOUT = {
    "03_Acceptance": ["DESKTOP_ACCEPTANCE_CHECKLIST_V3.3.md", "SCREENSHOT_CHECKLIST_V3.3.md"],
    "04_Design_System": ["DESIGN_SYSTEM_V3.3.json", "DESIGN_SYSTEM_GUIDE_V3.3.md"],
    "05_Layout_Engineering": ["LAYOUT_SPEC_V3.3.json", "VISUAL_INVENTORY_BEFORE_AFTER.csv", "VISUAL_INVENTORY_V3.2_BEFORE.json",
                              "VISUAL_INVENTORY_V3.3_AFTER.json", "GEOMETRY_COMPARISON_V3.3.md", "LAYOUT_OPERATIONS_LOG.json",
                              "FINGERPRINTS_V3.3.json"],
    "06_Consultant_Page": ["CONSULTANT_RESTORATION_REPORT_V3.3.md"],
    "07_QA_and_Regression": ["TEXT_FIT_AUDIT_V3.3.md", "TEXT_FIT_AUDIT_V3.3.json", "VISUAL_QA_REPORT_V3.3.md", "VISUAL_QA_V3.3.json",
                             "PROTECTED_DATA_REGRESSION_V3.3.md", "PROTECTED_DATA_FILES_V3.2.json", "SEMANTIC_MODEL_REGRESSION_V3.3.md",
                             "REPORT_REGRESSION_V3.3.json", "SCHEMA_VALIDATION_V3.3.json", "FORMAT_PROPERTIES_CHECK_V3.3.txt", "GATES_V3.3.json"],
    "08_Documentation": ["EXECUTIVE_WALKTHROUGH_V3.3_AR.md", "SETUP_AND_REFRESH_V3.3.md", "CHANGE_LOG_V3.3.md",
                         "V3.4_REPORTING_ARCHITECTURE_RECOMMENDATION.md"]}
REGISTER = [
    ("1", "PBIP project", "01_PowerBI_Project/"), ("2", "V3.2 portable data package", "02_Data_V3.2/"),
    ("3", "20 consultant workbooks (week 39)", "02_Data_V3.2_Workbooks/"),
    ("4", "Design system specification", "04_Design_System/"), ("5", "Machine-readable layout specification", "05_Layout_Engineering/LAYOUT_SPEC_V3.3.json"),
    ("6", "Before/after visual inventory", "05_Layout_Engineering/VISUAL_INVENTORY_BEFORE_AFTER.csv"),
    ("7", "Consultant restoration report", "06_Consultant_Page/CONSULTANT_RESTORATION_REPORT_V3.3.md"),
    ("8", "Geometry comparison", "05_Layout_Engineering/GEOMETRY_COMPARISON_V3.3.md"),
    ("9", "Text-fit audit", "07_QA_and_Regression/TEXT_FIT_AUDIT_V3.3.md"),
    ("10", "Visual QA report", "07_QA_and_Regression/VISUAL_QA_REPORT_V3.3.md"),
    ("11", "Protected data regression", "07_QA_and_Regression/PROTECTED_DATA_REGRESSION_V3.3.md"),
    ("12", "Semantic model regression", "07_QA_and_Regression/SEMANTIC_MODEL_REGRESSION_V3.3.md"),
    ("13", "Desktop acceptance checklist", "03_Acceptance/DESKTOP_ACCEPTANCE_CHECKLIST_V3.3.md"),
    ("14", "Screenshot checklist", "03_Acceptance/SCREENSHOT_CHECKLIST_V3.3.md"),
    ("15", "Arabic presentation walkthrough", "08_Documentation/EXECUTIVE_WALKTHROUGH_V3.3_AR.md"),
    ("16", "Setup / refresh instructions", "08_Documentation/SETUP_AND_REFRESH_V3.3.md"),
    ("17", "Change log", "08_Documentation/CHANGE_LOG_V3.3.md"), ("18", "Manifest", "RELEASE_MANIFEST.json / RELEASE_MANIFEST.md"),
    ("19", "V3.4 recommendation", "08_Documentation/V3.4_REPORTING_ARCHITECTURE_RECOMMENDATION.md")]


def scan(root):
    """Portability scan; a hit is allowed only if nothing absolute remains after removing the PBIP pDataRoot default literal."""
    hits, allowed = [], []
    for h in B.pipeline.portability_scan(root):
        rel = h.split(":", 1)[0].split("::")[0].replace(os.sep, "/")
        full = os.path.join(root, rel)
        try:
            txt = open(full, encoding="utf-8-sig").read()
        except (UnicodeDecodeError, OSError):
            hits.append(h)
            continue
        for lit in B.PBIP_DEFAULT_LITERALS:
            txt = txt.replace(lit, "")
        if B.pipeline.ABS_PATH.search(txt):
            hits.append(h)
        else:
            allowed.append(rel)
    return hits, allowed


B.package_scan = scan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v32-dir", required=True)
    ap.add_argument("--out", default=os.path.join(REPO, "releases"))
    a = ap.parse_args()
    gates = json.load(open(os.path.join(DOCS, "GATES_V3.3.json")))
    if not all(gates.values()):
        sys.exit(f"REFUSED: gates {gates}")
    data = os.path.join(a.v32_dir, "04_Consolidated_Exports", "Data")
    r = subprocess.run([sys.executable, os.path.join(HERE, "qa", "v33_visual_qa.py"), PROJ, data, os.devnull, "--no-negative"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("REFUSED: visual QA gate fails now\n" + r.stdout[-2000:])
    work = tempfile.mkdtemp(prefix="v33pkg_")
    root = os.path.join(work, NAME)
    os.makedirs(root)
    # 01 PBIP
    pb = os.path.join(root, "01_PowerBI_Project")
    os.makedirs(pb)
    shutil.copy2(os.path.join(PROJ, "PDC KPI Dashboard.pbip"), pb)
    ign = shutil.ignore_patterns("localSettings.json", "cache.abf", "__pycache__")
    for d in ("PDC_KPI_Dashboard.Report", "PDC_KPI_Dashboard.SemanticModel"):
        shutil.copytree(os.path.join(PROJ, d), os.path.join(pb, d), ignore=ign)
    # 02 data + workbooks, verified against the protected list
    prot = json.load(open(os.path.join(DOCS, "PROTECTED_DATA_FILES_V3.2.json")))
    shutil.copytree(data, os.path.join(root, "02_Data_V3.2"))
    wbd = os.path.join(root, "02_Data_V3.2_Workbooks")
    os.makedirs(wbd)
    for f in prot["workbooks"]:
        shutil.copy2(os.path.join(a.v32_dir, "01_Consultant_Workbooks", f), wbd)
    bad = [k for k, h in prot["data_root"].items() if B.sha(os.path.join(root, "02_Data_V3.2", k)) != h]
    bad += [k for k, h in prot["workbooks"].items() if B.sha(os.path.join(wbd, k)) != h]
    n_data = sum(len(f) for _, _, f in os.walk(os.path.join(root, "02_Data_V3.2")))
    if bad or n_data != len(prot["data_root"]):
        sys.exit(f"REFUSED: protected data differs {bad[:5]} ({n_data} files)")
    open(os.path.join(wbd, "README.md"), "w").write(
        "# Week-39 consultant workbooks (V3.2, unchanged)\n\nThe twenty workbooks of the accepted V3.2 package, byte-identical "
        "(SHA-256 in `07_QA_and_Regression/PROTECTED_DATA_FILES_V3.2.json`). Reference only: Power BI reads the CSV exports in "
        "`02_Data_V3.2`. Illustrative consultant names, fictional contractors, Demo_Flag = DEMO.\n")
    # 03-08 documents, 09 tools
    for folder, files in LAYOUT.items():
        os.makedirs(os.path.join(root, folder))
        for f in files:
            shutil.copy2(os.path.join(DOCS, f), os.path.join(root, folder, f))
    shutil.copy2(os.path.join(PROJ, "CONSULTANT_V3.3_ENGINEERED_BASELINE.json"), os.path.join(root, "06_Consultant_Page"))
    shutil.copy2(os.path.join(PROJ, "CONSULTANT_APPROVED_BASELINE.json"), os.path.join(root, "06_Consultant_Page"))
    for t in TOOLS:
        dst = os.path.join(root, "09_Tools", t)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(HERE, t), dst)
    fps = json.load(open(os.path.join(DOCS, "FINGERPRINTS_V3.3.json")))
    readme = f"""# {NAME}

**Executive visual engineering of the PDC HSSE Control Tower - demonstration environment, not an operational performance database.**
All data are the unchanged V3.2 package (weeks 1-38 synthetic history, week 39 reconciled demonstration, Demo_Flag = DEMO,
illustrative consultant names, fictional contractors).

Open: `01_PowerBI_Project/PDC KPI Dashboard.pbip` in Power BI Desktop, set parameter `pDataRoot` to the extracted `02_Data_V3.2`
folder, refresh (`08_Documentation/SETUP_AND_REFRESH_V3.3.md`). No developer tool is needed to view the report.

What changed: layout, formatting and presentation only (filter bar, full-name identity region, split card rows, wrapped Management
Focus, text-fit reflow, Release V3.3 labels). Data and semantic model are byte-identical to V3.2; 269 visuals, none created or deleted.

Status: static QA PASS (geometry, overlap, grid, card families, predicted text fit 0 failures, bindings, navigation, slicers; 7
negative controls caught). **Power BI Desktop rendering, refresh, PDF export and screenshots: NOT TESTED.** Final visual acceptance
is subject to Desktop rendering (`03_Acceptance`) and owner review.

## Deliverables register
""" + B.md_table(["#", "Deliverable", "Location"], [list(x) for x in REGISTER]) + "\n"
    open(os.path.join(root, "00_README_FIRST.md"), "w").write(readme)
    files = {}
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            files[os.path.relpath(p, root).replace(os.sep, "/")] = B.sha(p)
    man = {"release": NAME, "base": "V3.2 (git e5d353e)", "gates": gates, "fingerprints": fps,
           "counts": {"pages": 7, "visuals": 269, "measures": 177, "relationships": 16, "records": 474903, "w39_records": 12177,
                      "workbooks": 20}, "desktop": "NOT TESTED", "files": files}
    json.dump(man, open(os.path.join(root, "RELEASE_MANIFEST.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(root, "RELEASE_MANIFEST.md"), "w").write(
        f"# Release manifest {NAME}\n\n" + B.md_table(["Gate", "Result"], [[k, "PASS" if v else "FAIL"] for k, v in gates.items()]) +
        "\n\n" + B.md_table(["Fingerprint", "SHA-256"], [[k, f"`{v}`"] for k, v in fps.items()]) +
        f"\n\n{len(files)} files listed with SHA-256 in `RELEASE_MANIFEST.json`. Power BI Desktop: NOT TESTED.\n")
    hits, allowed = scan(root)
    if hits:
        sys.exit(f"REFUSED: portability {hits[:5]}")
    os.makedirs(a.out, exist_ok=True)
    zp = os.path.join(a.out, NAME + ".zip")
    B.zipdir(root, zp)
    v = B.verify_zip(zp, root, work)
    v["portability_allowed_pbip_default_literal"] = sorted(set(allowed))
    json.dump(v, open(os.path.join(a.out, NAME + ".verification.json"), "w"), indent=1)
    print(json.dumps({k: v[k] for k in ("zip", "size_bytes", "sha256", "entries", "status", "portability_after_extract")}, indent=1))
    shutil.rmtree(work, ignore_errors=True)
    sys.exit(0 if v["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
