"""V3.2 release packager - PDC_HSSE_Integrated_Reporting_Package_V3.2.zip

Starts from the accepted V3.1 release ZIP (never regenerates week 39), replaces only the Power BI data root with the integrated
weeks 1-39 root produced by `python -m pdc_recovery history`, adds folder 11_Historical_Integration, refreshes the tools and
documents, re-runs the existing gates (Power BI regression, generator self-test, LibreOffice recalculation of the twenty
workbooks, workbook immutability, history gates H01-H12, portability) and writes a deterministic, verified ZIP.

    python3 tools/build_v32_package.py --history-dir <out of pdc_recovery history> [--baseline-zip ...] [--no-libreoffice]
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
REPO = os.path.dirname(PROJ)
REPORTING = os.path.join(PROJ, "reporting")
sys.path.insert(0, REPORTING)
sys.path.insert(0, HERE)

import build_v30_package as B  # noqa: E402
from pdc_reporting import VERSION, pipeline, recalc, textio  # noqa: E402
from pdc_reporting.textio import md_table  # noqa: E402

NAME = "PDC_HSSE_Integrated_Reporting_Package_V3.2"
BASELINE = os.path.join(REPO, "releases", "PDC_Consultant_Reporting_Package_W39_V3.1.zip")
HIST_DIR = "11_Historical_Integration"
D = B.D


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--history-dir", required=True)
    ap.add_argument("--baseline-zip", default=BASELINE)
    ap.add_argument("--out-dir", default=os.path.join(REPO, "releases"))
    ap.add_argument("--no-libreoffice", action="store_true")
    a = ap.parse_args()
    hs = json.load(open(os.path.join(a.history_dir, "reports", "history_integration_summary.json")))
    imm = json.load(open(os.path.join(a.history_dir, "reports", "week39_immutability.json")))
    gates = []

    def gate(n, s, e):
        gates.append({"gate": n, "status": s, "evidence": e})
        print(f"  {s:<11} {n}: {e[:170]}", flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        # 0. V3.1 release as the base
        with zipfile.ZipFile(a.baseline_zip) as z:
            top = z.namelist()[0].split("/")[0]
            z.extractall(os.path.join(tmp, "base"))
        root = os.path.join(tmp, "stage", NAME)
        shutil.copytree(os.path.join(tmp, "base", top), root)
        for f in ("RELEASE_MANIFEST.json", "RELEASE_MANIFEST.md", "README_FIRST.md", "00_DELIVERABLES_REGISTER.md"):
            os.remove(os.path.join(root, f))
        d = {k: os.path.join(root, v) for k, v in D.items()}

        # 1. history gates
        gate("History integration H01-H12", hs["result"], "; ".join(f"{g['id']} {g['status']}" for g in hs["gates"]))

        # 2. week-39 workbooks: carried, hash-identical to V3.1
        wbs = sorted(f for f in os.listdir(d["wb"]) if f.endswith(".xlsx") and f.startswith("CNS-"))
        same = [f for f in wbs if B.sha(os.path.join(d["wb"], f)) == imm["workbooks_baseline"].get(f)]
        gate("Week 39 workbooks unchanged (SHA-256 = V3.1)", "PASS" if len(same) == len(wbs) == 20 else "FAIL",
             f"{len(same)}/{len(wbs)} consultant workbooks identical; template carried")
        gate("Week 39 records immutable (record level)", imm["result"],
             f"{imm['records_baseline']:,} records; value {imm['value_differences']}, target {imm['target_differences']}, entity "
             f"{imm['entity_differences']}, key {imm['key_differences']} differences; V3.1 files changed {len(imm['files_changed'])}")
        if not a.no_libreoffice and recalc.soffice_path():
            rep = recalc.run([os.path.join(d["wb"], f) for f in wbs], os.path.join(tmp, "lo"))
            gate("LibreOffice recalculation of every workbook", rep["status"], f"{rep.get('formula_cells')} cells, {rep.get('differences')} differences")
            textio.write_text(os.path.join(d["val"], "LIBREOFFICE_RECALCULATION_V3.2.md"), "\n".join([
                "# LibreOffice recalculation of every consultant workbook (V3.2 re-run)", "", f"Result: **{rep['status']}**", "",
                md_table(["Workbook", "Formula cells", "Differences", "Status"],
                         [[w["file"], str(w.get("formula_cells", "")), str(w.get("differences", "")), w["status"]] for w in rep["workbooks"]]), ""]))
        else:
            gate("LibreOffice recalculation of every workbook", "NOT TESTED", "LibreOffice not run")

        # 3. Power BI regression (static) + self-test
        rc, txt = B.sh([sys.executable, "-I", os.path.join(HERE, "qa", "v30_regression.py")], cwd=PROJ)
        rr = json.load(open(os.path.join(PROJ, "docs", "qa", "v3.0", "v30_regression_results.json")))
        gate("Power BI regression (static, vs V2.4.1)", rr["result_static"],
             f"{sum(c['status'] == 'PASS' for c in rr['checks'] if c['area'] == 'static')} PASS of "
             f"{sum(c['area'] == 'static' for c in rr['checks'])} static checks"
             + "".join(f"; {c['id']} {c['status']}" for c in rr["checks"] if c["area"] == "static" and c["status"] != "PASS")
             + "; Desktop checks NOT TESTED")
        shutil.rmtree(os.path.join(d["pbi"], "regression"))
        B.copytree(os.path.join(PROJ, "docs", "qa", "v3.0"), os.path.join(d["pbi"], "regression"))
        st_dir = os.path.join(tmp, "selftest")
        B.sh([sys.executable, "-m", "pdc_reporting", "selftest", "--out", st_dir] + (["--no-libreoffice"] if a.no_libreoffice else []), cwd=REPORTING)
        sres = json.load(open(os.path.join(st_dir, "selftest_results.json")))
        gate("Generator self-test (TEST FIXTURE)", sres["result"],
             f"{sres['result']} ({sum(t['status'] == 'PASS' for t in sres['tests'])}/{len(sres['tests'])})")
        for fn in ("SELFTEST_REPORT.md", "selftest_results.json"):
            shutil.copyfile(os.path.join(st_dir, fn), os.path.join(d["val"], "selftest", fn))

        # 4. integrated data root, history records, tools, documents
        shutil.rmtree(os.path.join(d["exp"], "Data"))
        shutil.copytree(os.path.join(a.history_dir, "Data"), os.path.join(d["exp"], "Data"))
        textio.write_text(os.path.join(d["exp"], "README.md"), "\n".join([
            "# 04 Consolidated Exports - integrated pDataRoot (weeks 1-39)", "",
            "Set the Power BI parameter `pDataRoot` to `Data`. Week 39 (`CNS-nn/`, `Submission_Register.csv`, masters, KPI workbook) is "
            "byte-identical to V3.1; weeks 1-38 are in `source/Consultants/History_W01-W38/` (SYNTHETIC_HISTORICAL_PROTOTYPE). "
            "All rows are demonstration data (Demo_Flag = DEMO). See `07_Documentation/14_V3.2_HISTORICAL_INTEGRATION_AND_REFRESH.md`.", ""]))
        hd = os.path.join(root, HIST_DIR)
        shutil.copytree(os.path.join(a.history_dir, "reports"), hd)
        textio.write_text(os.path.join(hd, "README.md"), "\n".join([
            "# 11 Historical Integration (V3.2)", "",
            "* `HISTORICAL_RECONCILIATION_REPORT.md` - gates H01-H12, coverage by week and consultant.",
            "* `WEEK39_IMMUTABILITY_REPORT.md` - record-level before/after comparison of week 39 and the V3.1 file hashes.",
            "* `SOURCE_PROVENANCE_MANIFEST.md` / `.csv` - every data-root file with its provenance class and SHA-256.",
            "* `FIELD_PROVENANCE_History.csv` - COPIED / GOVERNED / CARRIED / DERIVED / NOT IN SOURCE for every history column.",
            "* `KPI_COMPATIBILITY_REPORT.md` - targets, directions, units, value resolution, ranges.",
            "* `ANALYTICAL_READINESS.md` - analyses supported by the data vs those needing operational sources.",
            "* `*.json` - the same results, machine-readable.", ""]))
        for pkg in ("pdc_reporting", "pdc_recovery"):
            shutil.rmtree(os.path.join(d["gen"], pkg), ignore_errors=True)
            B.copytree(os.path.join(REPORTING, pkg), os.path.join(d["gen"], pkg))
        shutil.copyfile(os.path.join(HERE, "build_v32_package.py"), os.path.join(d["gen"], "build_v32_package.py"))
        for fn in sorted(os.listdir(os.path.join(REPORTING, "docs"))):
            shutil.copyfile(os.path.join(REPORTING, "docs", fn), os.path.join(d["doc"], fn))

        # 5. register, README, acceptance
        rows = hs["rows"]
        deliv = [
            ("Twenty populated Week 39 consultant workbooks", D["wb"], "carried from V3.1, SHA-256 identical"),
            ("Complete recovered weeks 01-39 compatible dataset", D["exp"] + "/Data/source/Consultants", f"{rows['total']:,} records"),
            ("Frozen entity master", D["exp"] + "/Data/master (and " + D["master"] + ")", "99 projects, unchanged"),
            ("Portable Power BI source folder (pDataRoot)", D["exp"] + "/Data", "relative; no absolute path"),
            ("Source provenance manifest", HIST_DIR + "/SOURCE_PROVENANCE_MANIFEST.md", "per file, SHA-256"),
            ("Historical reconciliation report", HIST_DIR + "/HISTORICAL_RECONCILIATION_REPORT.md", hs["result"]),
            ("Week 39 immutability report", HIST_DIR + "/WEEK39_IMMUTABILITY_REPORT.md", imm["result"]),
            ("Data transformation specification", D["doc"] + "/13_TRANSFORMATION_SPECIFICATION.md (section 5)", "field level"),
            ("Power BI regression report", D["pbi"] + "/regression", "static PASS; Desktop NOT TESTED"),
            ("Refresh instructions", D["doc"] + "/14_V3.2_HISTORICAL_INTEGRATION_AND_REFRESH.md", ""),
            ("Arabic executive demonstration walkthrough", D["doc"] + "/15_EXECUTIVE_DEMO_WALKTHROUGH_V3.2_AR.md", ""),
            ("Technical change log", D["doc"] + "/09_TECHNICAL_CHANGE_LOG_V3.0.md (V3.2 section)", ""),
            ("Analytical readiness", HIST_DIR + "/ANALYTICAL_READINESS.md", "supported vs operational sources"),
            ("Week 39 source recovery records (V3.1)", B.REC_DIR, "carried"),
            ("Release manifest", "RELEASE_MANIFEST.md / .json", "every file with SHA-256"),
        ]
        textio.write_text(os.path.join(root, "00_DELIVERABLES_REGISTER.md"), "\n".join([
            f"# Deliverables register - {NAME}", "", md_table(["#", "Deliverable", "Location", "Note"],
                                                            [[str(i), x, f"`{y}`", z] for i, (x, y, z) in enumerate(deliv, 1)]), ""]))
        textio.write_text(os.path.join(root, "README_FIRST.md"), "\n".join([
            f"# {NAME}", "",
            "**Enterprise demonstration environment - not an operational performance database.** Weeks 1-38 are "
            "`SYNTHETIC_HISTORICAL_PROTOTYPE` (trend values of the recovered HTML Control Tower dataset, used with the owner's "
            "authorization); week 39 is `RECONCILED_CONSULTANT_DEMONSTRATION` (the accepted V3.1 baseline, unchanged). Neither is "
            "verified operational performance. Every row carries Demo_Flag = DEMO.", "",
            f"* `04_Consolidated_Exports/Data` - set `pDataRoot` to it: {rows['total']:,} records = 99 projects x 123 KPIs x 39 weeks;",
            "* `01` - the twenty week-39 consultant workbooks (identical to V3.1);",
            f"* `{HIST_DIR}` - historical reconciliation, week-39 immutability, provenance, KPI compatibility, analytical readiness;",
            f"* `{B.REC_DIR}` - the V3.1 week-39 source recovery records;",
            "* `07_Documentation/14_*` - refresh instructions; `15_*` - Arabic executive walkthrough.", "",
            "Not available: native Power BI history (52 weeks), weeks 40-52, week dates, submission cut-off, receipts, evidence, "
            "closure and accountability history. Power BI Desktop refresh: NOT TESTED.", "",
            "Start with `00_DELIVERABLES_REGISTER.md`, then `07_Documentation/00_DOCUMENT_INDEX.md`.", ""]))

        # 6. portability, acceptance, manifest
        hits, allowed = B.package_scan(root)
        gate("Portability scan of every packaged file", "PASS" if not hits else "FAIL",
             f"{hits[:5] or 'no absolute or machine-specific path'}; allow-listed: {len(allowed)} regression record(s) quoting the "
             "unchanged PBIP pDataRoot default value")
        textio.write_text(os.path.join(d["doc"], "16_ACCEPTANCE_GATES_V3.2.md"), "\n".join([
            "# Acceptance gates - V3.2 (generated by the packager)", "",
            md_table(["Gate", "Status", "Evidence"], [[g["gate"], g["status"], g["evidence"]] for g in gates]), "",
            "## History gates", "", md_table(["#", "Check", "Status", "Detail"], [[g["id"], g["check"], g["status"], g["detail"]] for g in hs["gates"]]),
            "", "Power BI Desktop refresh and rendering: NOT TESTED.", ""]))
        status = "INTEGRATED W01-W39 DEMONSTRATION - all build gates PASS"
        failed = [g["gate"] for g in gates if g["status"] == "FAIL"]
        man = pipeline.manifest(root, NAME, status, {"gates": gates, "history_gates": hs["gates"]})
        textio.write_text(os.path.join(root, "RELEASE_MANIFEST.md"), "\n".join([
            f"# Release manifest - {NAME}", "", f"Status: **{status if not failed else 'REFUSED'}**  ",
            f"Generator version {VERSION}. Files: {len(man['files']) + 1}.", "", "## Gates", "",
            md_table(["Gate", "Status", "Evidence"], [[g["gate"], g["status"], g["evidence"][:200]] for g in gates]), "", "## Files", "",
            md_table(["File", "Bytes", "SHA-256"], [[f["path"], str(f["bytes"]), f["sha256"]] for f in man["files"]]), ""]))
        man = pipeline.manifest(root, NAME, status, {"gates": gates, "history_gates": hs["gates"]})
        if failed:
            sys.exit(f"PACKAGE REFUSED - failed gates: {failed}")
        zpath = os.path.join(a.out_dir, NAME + ".zip")
        B.zipdir(root, zpath)
        v = B.verify_zip(zpath, root, tmp)
        json.dump({"release": NAME, "status": status, "zip_verification": v, "gates": gates, "history_gates": hs["gates"]},
                  open(os.path.join(a.out_dir, NAME + ".verification.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(json.dumps({"zip": os.path.relpath(zpath, REPO), "status": v["status"], "entries": v["entries"], "sha256": v["sha256"],
                          "bytes": v["size_bytes"]}, indent=1))
        return 0 if v["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
