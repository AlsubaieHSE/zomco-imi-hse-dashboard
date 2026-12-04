"""python -m pdc_recovery run --workbooks DIR --datajson data.json [--audit W39_INTEGRATION_AUDIT.md] --master ENTITY_MASTER --out OUT

Steps: inventory -> baseline verification -> dataset comparison -> compatibility transform -> V3.0 build (week 202639)
-> recovered submission register promoted into the built data root -> five-stage record reconciliation -> historical
coverage. Exit 0 only when every step is PASS (historical coverage gaps are reported, not failed)."""
import argparse
import collections
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from pdc_reporting import contract as C, pipeline, textio  # noqa: E402
from pdc_reporting.textio import md_table  # noqa: E402

from pdc_recovery import VERSION, chain, sources as S, transform as T  # noqa: E402

WEEK_KEY = 202639
REFERENCE = [  # the previous W39 audit (W39_INTEGRATION_AUDIT.md) - historical reference results, not acceptance targets
    ("Consultants", 20), ("Unique contracts", 99), ("Operational KPIs", 123), ("Week 39 export records", 12177),
    ("Populated KPI values", 11621), ("Blank / No Data values", 556), ("Required consultant inputs", 8514),
    ("Completed inputs", 8116), ("Completion %", 95.33), ("Locally ready projects", 27), ("Incomplete projects", 72),
    ("Evidence references", 0)]


def parse_audit(path):
    if not path or not os.path.isfile(path):
        return {}
    rows = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\|\s*(CNS-\d+)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)/(\d+)\s*\|\s*([\d.]+)%\s*\|\s*(\d+)\s*\|", line)
        if m:
            rows[m.group(1)] = {"name": m.group(2), "projects": int(m.group(3)), "entered": int(m.group(4)),
                                "required": int(m.group(5)), "pct": float(m.group(6)), "evidence": int(m.group(7))}
    return rows


def verify_baseline(W, audit_rows):
    inp = [i for w in W for i in w["inputs"]]
    st = {}
    for w in W:
        st.update(S.recompute_project_status(w))
    req = [i for i in inp if i["Route"] in S.CONSULTANT_ROUTES]
    ent = [i for i in req if not S._blank(i["Actual_Value"])]
    readiness = collections.Counter(v["Readiness"] for v in st.values())
    measured = {"Consultants": len({w["consultant"]["Consultant_ID"] for w in W}),
                "Unique contracts": len({p["Contract_No"] for w in W for p in w["projects"]}),
                "Operational KPIs": len({m["KPI_Code"] for w in W for m in w["kpi_master"]}),
                "Week 39 export records": sum(len(w["data_export"]) for w in W),
                "Populated KPI values": sum(1 for i in inp if not S._blank(i["Actual_Value"])),
                "Blank / No Data values": sum(1 for i in inp if S._blank(i["Actual_Value"])),
                "Required consultant inputs": len(req), "Completed inputs": len(ent),
                "Completion %": round(100 * len(ent) / len(req), 2) if req else None,
                "Locally ready projects": readiness.get("Ready (Local Validation)", 0),
                "Incomplete projects": readiness.get("Draft / Incomplete", 0),
                "Evidence references": sum(1 for i in inp if not S._blank(i["Evidence_Reference"]))}
    rows = [{"figure": n, "reference": ref, "measured": measured[n], "status": "MATCH" if measured[n] == ref else "DIFFERENT"}
            for n, ref in REFERENCE]
    per = []
    for w in W:
        cid = w["consultant"]["Consultant_ID"]
        mine = [st[p["Contract_No"]] for p in w["projects"]]
        m = {"projects": len(mine), "entered": sum(x["Entered"] for x in mine), "required": sum(x["Required"] for x in mine),
             "evidence": sum(x["Evidence"] for x in mine)}
        m["pct"] = round(100 * m["entered"] / m["required"], 1) if m["required"] else None
        a = audit_rows.get(cid, {})
        diffs = [k for k in ("projects", "entered", "required", "pct", "evidence") if a and a.get(k) != m[k]]
        per.append({"Consultant_ID": cid, **m, "audit": a, "status": "MATCH" if a and not diffs else ("DIFFERENT: " + ", ".join(diffs) if a else "NOT IN AUDIT")})
    checks = {"workbook structure issues": sum(len(w["issues"]) for w in W),
              "formula cells (all workbooks)": sum(w["formula_cells"] for w in W),
              "cached formula errors": sum(len(w["formula_errors"]) for w in W),
              "Data_Export cached value = input cell (mismatches)": None}
    idx = {(i["Contract_No"], i["KPI_Code"]): i for i in inp}
    mism = 0
    for w in W:
        for r in w["data_export"]:
            i = idx.get((str(r["Contract_No"]), r["KPI_Code"]))
            a = None if S._blank(r["KPI_Value"]) else r["KPI_Value"]
            b = None if i is None or S._blank(i["Actual_Value"]) else i["Actual_Value"]
            mism += (i is None) or (a != b) or (r["Target"] != i["Target"])
    checks["Data_Export cached value = input cell (mismatches)"] = mism
    summ = sum(1 for w in W for s in w["portfolio_summary"]
               for k in ("Entered", "Required", "Evidence", "Readiness") if s[k] != st[s["Contract_No"]][k])
    checks["Portfolio Summary cached = recomputed (mismatches)"] = summ
    ok = all(r["status"] == "MATCH" for r in rows) and all(p["status"] == "MATCH" for p in per) and \
        checks["workbook structure issues"] == 0 and checks["cached formula errors"] == 0 and mism == 0 and summ == 0
    return {"result": "PASS" if ok else "DIFFERENCES FOUND", "figures": rows, "per_consultant": per, "integrity": checks}


def compare_datasets(W, D):
    km = W[0]["kpi_master"]
    kd = {k["code"]: k for k in D["kpis"]}
    dmap = {"H": "Higher is better", "L": "Lower is better"}
    kdiff = []
    for m in km:
        k = kd.get(m["KPI_Code"])
        if not k:
            kdiff.append((m["KPI_Code"], "absent in data.json"))
            continue
        for a, b in (("name", "KPI_Name"), ("desc", "Description"), ("domain", "Domain"), ("route", "V2_Input_Route"),
                     ("evidence", "Evidence_Requirement")):
            if k[a] != m[b]:
                kdiff.append((m["KPI_Code"], a))
        if float(k["target"]) != float(m["Target"]):
            kdiff.append((m["KPI_Code"], "target"))
        if not str(m["Performance_Direction"]).startswith(dmap.get(k["dir"], "?")):
            kdiff.append((m["KPI_Code"], "direction"))
    wp = {p["Contract_No"]: p for w in W for p in w["projects"]}
    pdiff = [(p["no"], a) for p in D["projects"] for a, b in (("name", "Project_Name"), ("area", "Operation_Area"),
                                                               ("cns", "Consultant_ID"), ("site", "Site_Location"))
             if p["no"] in wp and p[a] != wp[p["no"]][b]]
    meta = D["meta"]
    return {"kpi_definition_differences": kdiff, "project_attribute_differences": pdiff,
            "projects_only_in_datajson": sorted(set(p["no"] for p in D["projects"]) - set(wp)),
            "projects_only_in_workbooks": sorted(set(wp) - set(p["no"] for p in D["projects"])),
            "datajson_meta": {k: meta[k] for k in meta if k != "scale"},
            "rated_flags": collections.Counter("rated" if k["rated"] else "not rated" for k in D["kpis"]),
            "schemas": {"workbook Data_Export columns": S.EXPORT_COLS, "datajson project fields": sorted(D["projects"][0]),
                        "datajson KPI fields": sorted(D["kpis"][0]), "datajson value layout": meta.get("layout"),
                        "datajson extra tables": sorted(k for k in D if not k.startswith("_") and k not in ("meta", "projects", "kpis", "values"))}}


def _md_baseline(b):
    L = ["# Baseline verification - recovered W39 package", "",
         "The figures of the previous W39 audit are treated as historical reference results. Every figure below was "
         "re-measured independently from the raw cells of the 20 recovered workbooks (input cells, not cached formula "
         "results); the cached workbook results were then compared with the re-computation.", "",
         f"Result: **{b['result']}**", "", "## Headline figures", "",
         md_table(["Figure", "Reference (previous audit)", "Independently measured", "Status"],
                  [[r["figure"], str(r["reference"]), str(r["measured"]), r["status"]] for r in b["figures"]]), "",
         "Definitions used (from the workbooks' own formulas): required input = KPI row whose V2 Input Route is "
         "'Current Consultant Input' or 'Mixed'; completed = required row with a non-blank Actual Value; locally ready = "
         "every required row of the project completed; evidence = non-blank Evidence / Reference cell.", "",
         "## Per consultant", "",
         md_table(["Consultant", "Projects", "Entered / Required", "Completion %", "Evidence", "Audit row", "Status"],
                  [[p["Consultant_ID"], str(p["projects"]), f"{p['entered']}/{p['required']}", str(p["pct"]), str(p["evidence"]),
                    f"{p['audit'].get('entered')}/{p['audit'].get('required')} ({p['audit'].get('pct')}%)" if p["audit"] else "-", p["status"]]
                   for p in b["per_consultant"]]), "", "## Workbook integrity", "",
         md_table(["Check", "Result"], [[k, str(v)] for k, v in b["integrity"].items()]), ""]
    return "\n".join(L)


def _md_compare(c, cov):
    L = ["# Dataset comparison - HTML prototype dataset vs consultant workbooks vs native Power BI dataset", "",
         "| Dataset | What it is | Periods | Records | Status in V3.1 |", "|---|---|---|---|---|",
         f"| Consultant workbooks (20) | the W39 consultant input package | week 39 only | 12,177 | recovered - authoritative W39 source |",
         f"| data.json (HTML prototype) | prototype dataset: 99 x 123 x {cov['recovered_weeks']} | weeks 1-{cov['recovered_weeks']} | "
         f"{cov['recovered_cells']:,} cells | week 39 = workbooks exactly; weeks 1-{cov['recovered_weeks'] - 1} generated by the prototype (synthetic trend) |",
         f"| Native Power BI dataset | the V2.x model's fact table (per data.json meta) | {cov['native_weeks']} weeks | "
         f"{cov['native_records']:,} | **NOT RECOVERED** - only inside the compressed model cache; never readable by the prototype either |", "",
         "## Schemas", ""]
    for k, v in c["schemas"].items():
        L.append(f"* **{k}**: {', '.join(v) if isinstance(v, list) else v}")
    L += ["", "## KPI definitions (data.json vs KPI Master (Technical))", "",
          f"Differences: **{len(c['kpi_definition_differences'])}** {c['kpi_definition_differences'][:20] or ''} "
          "(name, description, domain, route, evidence requirement, target, direction compared for all 123 KPIs).",
          f"Rated flags (data.json only; the workbooks carry none): {dict(c['rated_flags'])}.", "",
          "## Projects", "",
          f"Attribute differences (name, area, consultant, site): **{len(c['project_attribute_differences'])}**; "
          f"only in data.json: {c['projects_only_in_datajson'] or 'none'}; only in workbooks: {c['projects_only_in_workbooks'] or 'none'}.", "",
          "## data.json meta", "", md_table(["Key", "Value"], [[k, str(v)] for k, v in c["datajson_meta"].items()]), ""]
    return "\n".join(L)


def _md_chain(r):
    L = ["# Week 39 reconciliation - record level, five stages", "",
         "Record = Consultant_ID x Contract_No x KPI_Code, week 39. Every record of every stage is compared; nothing is sampled.", "",
         f"Result: **{r['result']}**", "",
         md_table(["Stage", "Records", "Populated values"], [[k, f"{v:,}", f"{r['populated_values_per_stage'][k]:,}"]
                                                         for k, v in r["records_per_stage"].items()]), "",
         md_table(["Check", "Count"], [["Records missing in at least one stage", str(len(r["missing_or_unmatched"]))],
                                       ["KPI value differences (blank must stay blank)", str(len(r["value_differences"]))],
                                       ["Target differences", str(len(r["target_differences"]))],
                                       ["Consolidated rows failing an entity check", str(r["entity_failure_count"])]]), "",
         "Entity checks on every consolidated row: contract frozen in projects_master.csv; consultant assignment equals the "
         "frozen assignment; consultant name = governed name; Contractor_ID = frozen ID; contractor name = governed fictional "
         "display name; project name = frozen governed name.", ""]
    for title, key in (("Missing or unmatched records", "missing_or_unmatched"), ("Value differences", "value_differences"),
                       ("Target differences", "target_differences"), ("Entity failures (first 200)", "entity_failures")):
        L += [f"## {title}", "", "none" if not r[key] else "```\n" + "\n".join(json.dumps(x) for x in r[key]) + "\n```", ""]
    return "\n".join(L)


def _md_history(h):
    L = ["# Historical coverage reconciliation", "",
         f"The native Power BI baseline covers **{h['native_weeks']} weeks / {h['native_records']:,} records** (99 projects x 123 KPIs "
         f"x 52 weeks). The recovered sources cover **{h['recovered_weeks']} weeks**. Only week {h['recovered_weeks']} is workbook-backed.", "",
         "* The V3.1 portable data root contains **week 39 only** (12,177 records from the recovered workbooks). Nothing is deleted "
         "or overwritten: the native history was never available in this repository, and it is not replaced by prototype values.",
         "* data.json weeks 1-38 were generated by the HTML prototype for trend display ('earlier prototype weeks remain synthetic'). "
         "They are kept unchanged inside the recovered data.json and are **not** written to the Power BI source files, because "
         "they are not the native history.",
         "* Weeks 40-52 exist only in the native dataset and are **NOT RECOVERED**.", "",
         "To restore the native history: export the V2.x model's FactKPI (or its source Data_Export.csv files) for weeks 1-52 "
         "and place it next to the W39 files - see the setup guide. Missing fields for those periods: every one of the 27 export columns.", "",
         md_table(["Week", "Cells", "Populated", "Blank", "Provenance"],
                  [[str(w["Week_No"]), f"{w['cells']:,}", f"{w['populated']:,}", f"{w['blank']:,}", w["provenance"]] for w in h["weeks"]]), ""]
    return "\n".join(L)


def _md_inventory(W, D_path, wb_dir):
    rows = []
    for w in W:
        p = os.path.join(wb_dir, w["file"])
        rows.append([w["file"], textio.sha256_file(p)[:16] + "...", w["consultant"]["Consultant_ID"], w["consultant"]["Consultant_Name"],
                     str(len(w["projects"])), ", ".join(p["Contract_No"] for p in w["projects"]), str(len(w["inputs"])),
                     str(len(w["data_export"])), f"{w['consultant']['Week_Label']} {w['consultant']['Reporting_Year']}",
                     str(w["formula_cells"]), str(len(w["formula_errors"]))])
    return "\n".join([
        "# Recovered source inventory", "",
        "Every recovered workbook states 'PROTOTYPE / SYNTHETIC INPUT. NOT AN APPROVAL SYSTEM' on its Instructions sheet and "
        "'PROTOTYPE / SYNTHETIC DATA' on every project sheet. The data is demonstration data; it is processed as such (Demo_Flag = DEMO).", "",
        "Sheets per workbook: Instructions, Portfolio Summary, Data_Export (28 columns), KPI Master (Technical) (123 KPIs, 15 columns), "
        "Lists (Technical) (weeks 1-52), one input sheet per contract (123 KPI rows, columns A-R).", "",
        md_table(["Workbook", "SHA-256", "Consultant", "Name", "Projects", "Contracts", "KPI rows", "Data_Export rows", "Period",
                  "Formula cells", "Formula errors"], rows), "",
        f"data.json SHA-256: `{textio.sha256_file(D_path)}`", ""])


def run(a):
    contract = C.load()
    os.makedirs(a.out, exist_ok=True)
    rep = os.path.join(a.out, "reports")
    os.makedirs(rep, exist_ok=True)
    print("1/7 transform (reads every workbook)...")
    t = T.transform(a.workbooks, a.datajson, a.master, os.path.join(a.out, "compat"), contract)
    W, D = t["W"], t["D"]
    print("2/7 baseline verification")
    b = verify_baseline(W, parse_audit(a.audit))
    textio.write_json(os.path.join(rep, "baseline_verification.json"), b)
    textio.write_text(os.path.join(rep, "BASELINE_VERIFICATION.md"), _md_baseline(b))
    textio.write_text(os.path.join(rep, "RECOVERED_SOURCE_INVENTORY.md"), _md_inventory(W, a.datajson, a.workbooks))
    print("3/7 dataset comparison + historical coverage")
    cmp_ = compare_datasets(W, D)
    cov = chain.history_coverage(D)
    textio.write_json(os.path.join(rep, "dataset_comparison.json"), cmp_)
    textio.write_text(os.path.join(rep, "DATASET_COMPARISON.md"), _md_compare(cmp_, cov))
    textio.write_json(os.path.join(rep, "historical_coverage.json"), cov)
    textio.write_text(os.path.join(rep, "HISTORICAL_COVERAGE_RECONCILIATION.md"), _md_history(cov))
    print("4/7 V3.0 build, week 202639 (reconstruct)")
    out_build = os.path.join(a.out, "build")
    res = pipeline.build(os.path.join(a.out, "compat", "Data"), WEEK_KEY, out_build, contract=contract)
    print(f"    QA {res['qa_result']}; freeze {res['freeze']}; reconciliation {res['reconciliation']}")
    print("5/7 promote the recovered W39 submission register into the built data root")
    data_out = os.path.join(out_build, "04_Consolidated_Exports", "Data")
    for rel in (("source", "Consultants", "Submission_Register.csv"), ("master", "kpi_input_routing.csv")):
        shutil.copyfile(os.path.join(a.out, "compat", "Data", *rel), os.path.join(data_out, *rel))
    print("6/7 five-stage record reconciliation")
    ch = chain.run(W, D, os.path.join(a.out, "compat", "Data"), os.path.join(out_build, "01_Consultant_Workbooks"), data_out)
    textio.write_json(os.path.join(rep, "w39_end_to_end_reconciliation.json"), ch)
    textio.write_text(os.path.join(rep, "W39_END_TO_END_RECONCILIATION.md"), _md_chain(ch))
    print("7/7 summary")
    summary = {"recovery_version": VERSION, "transform": {k: v for k, v in t.items() if k not in ("W", "D", "mapping", "rows")},
               "baseline_verification": b["result"], "build": {k: res[k] for k in ("mode", "qa_result", "freeze", "reconciliation")},
               "end_to_end_reconciliation": ch["result"], "history": {k: cov[k] for k in cov if k != "weeks"}}
    ok = (not t["issues"] and not t["unbound"] and b["result"] == "PASS" and res["qa_result"] == "PASS" and res["freeze"] == "PASS"
          and all(v == "PASS" for v in res["reconciliation"].values()) and ch["result"] == "PASS")
    summary["result"] = "PASS" if ok else "FAIL"
    textio.write_json(os.path.join(rep, "recovery_summary.json"), summary)
    print(json.dumps(summary, indent=1, default=str))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(prog="pdc_recovery")
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--workbooks", required=True, help="folder holding the 20 *_Weekly_KPI_Input_V2.xlsx workbooks")
    r.add_argument("--datajson", required=True)
    r.add_argument("--audit", help="W39_INTEGRATION_AUDIT.md (optional; per-consultant reference figures)")
    r.add_argument("--master", required=True, help="the V2.4.1 governed entity master folder")
    r.add_argument("--out", required=True)
    h = sp.add_parser("history", help="V3.2: add data.json weeks 1-38 to the accepted V3.1 data root (week 39 frozen)")
    h.add_argument("--datajson", required=True)
    h.add_argument("--baseline-zip", required=True, help="the accepted V3.1 release ZIP (its week-39 data root and workbooks)")
    h.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out) and os.listdir(a.out):
        sys.exit(f"refused: output folder is not empty: {a.out}")
    if a.cmd == "history":
        from . import history
        s = history.integrate(a.datajson, a.baseline_zip, a.out)
        print(json.dumps({k: s[k] for k in ("result", "rows", "dims")}, indent=1))
        for g in s["gates"]:
            print(f"  {g['status']:<5} {g['id']} {g['check']}: {g['detail'][:150]}")
        return 0 if s["result"] == "PASS" else 1
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
