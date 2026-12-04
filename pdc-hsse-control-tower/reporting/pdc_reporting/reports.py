"""Markdown renderings of the machine-readable results (the JSON files remain the record of truth)."""
import json

from . import VERSION
from .textio import md_table

FIXTURE_BANNER = ("> **TEST FIXTURE RUN** - every value below comes from the synthetic self-test data root (TST-nn consultants, "
                  "TEST-C-nnn contracts, TK nn KPIs). It proves the mechanism only; it is not a result on PDC data.\n")


def _banner(test_fixture):
    return FIXTURE_BANNER + "\n" if test_fixture else ""


def inventory_md(inv):
    rows = []
    for i in inv["items"]:
        rows.append([i["source"], i["path"] + (f" (sheet '{i['sheet']}')" if i.get("sheet") else ""), i["requirement"], i["status"], i["detail"]])
    out = [f"# Source inventory (generator {VERSION})", "",
           f"Data root found: **{'yes' if inv['data_root_present'] else 'no'}**. "
           f"Blocking (required and missing/invalid): **{len(inv['blocking'])}**" + (": " + ", ".join(inv["blocking"]) if inv["blocking"] else ""),
           "", md_table(["Source", "Location below pDataRoot", "Requirement", "Status", "Detail"], rows), "",
           "## Column contracts", ""]
    for i in inv["items"]:
        if i.get("columns"):
            out += [f"**{i['source']}** - grain: {', '.join(i['grain']) if i.get('grain') else 'n/a'}", "",
                    ", ".join(f"`{c}`" for c in i["columns"]), ""]
    return "\n".join(out)


def freeze_md(frz, test_fixture=False):
    out = [f"# Master freeze report (projects_master.csv, append-only)", "", _banner(test_fixture),
           f"Contracts in the exports: **{frz['contracts_in_exports']}** - rows kept verbatim: **{frz['rows_kept_verbatim']}** - "
           f"rows appended: **{frz['rows_appended']}** - result: **{frz['result']}**", "",
           md_table(["Check", "Status", "Detail"], [[c["check"], c["status"], c["detail"]] for c in frz["checks"]]), "",
           "## Stability probes (in memory; nothing written)", "",
           "Each scenario re-binds the project names after a change. With the frozen master no existing name may move; the "
           "'without freeze' column shows what the catalogue binding alone would have done.", "",
           md_table(["Scenario", "Names changed (frozen)", "Names changed (without freeze)"],
                    [[p["scenario"], p["names_changed_with_frozen_master"], p["names_changed_without_freeze"]] for p in frz["stability_probes"]]),
           "", f"Binding methods after the freeze: {json.dumps(frz['binding_methods_after_freeze'])}"]
    return "\n".join(out)


def reconciliation_md(rec, test_fixture=False):
    r = rec["result"]
    out = [f"# Week {rec['target_week'] % 100} reconciliation - consolidated exports vs original exports", "", _banner(test_fixture),
           f"Export-name mode: **{rec['mode']}**", "",
           md_table(["Test", "Result"], [[k.replace("_", " "), v] for k, v in r.items()]), "",
           "## Row matching (grain = Consultant_ID x Contract_No x KPI_Code x Reporting_Year x Week_No)", "",
           md_table(["Scope", "Rows", "Matched", "Missing in new", "Extra in new", "Duplicates"],
                    [["Target week (regenerated)", rec["target"]["source_rows"], rec["target"]["matched"], rec["target"]["missing_in_new"],
                      rec["target"]["extra_in_new"], rec["target"]["duplicates_in_new"]],
                     ["All other rows (history)", rec["history"]["rows"], rec["history"]["matched"], rec["history"]["missing_in_new"],
                      rec["history"]["extra_in_new"], "-"]]), "",
           "## Field classes", "",
           "business = identical; derived = carried unchanged (recomputed Achievement_Pct within 0.01); label = governed label; "
           "lineage = Source_File is the generated workbook; additive = Contractor_ID.", "",
           md_table(["Class", "Mismatching cells by column"], [[k, json.dumps(v) if v else "none"] for k, v in rec["classes"].items()]), "",
           "## Missing values", "", md_table(["Measure", "Count"], [[k.replace("_", " "), v] for k, v in rec["missing_values"].items()]), "",
           "## Scope (original vs new)", "",
           md_table(["Measure", "Original", "New"], [[k.replace("_", " "), v[0], v[1]] for k, v in rec["scope"].items() if isinstance(v, list)]),
           "", f"Reference expectations from the brief (not verified facts): {json.dumps(rec['scope']['reference_expectation'])}", "",
           f"## Aggregates per consultant x week: {rec['aggregate']['groups']} group(s), {rec['aggregate']['differing_groups']} differing", "",
           md_table(["Consultant", "Week", "Rows", "Values", "Sum value", "Sum target", "Contracts", "Status"],
                    [[a["consultant"], a["week"], a.get("rows"), a.get("values"), a.get("sum_value"), a.get("sum_target"), a.get("contracts"),
                      a["status"]] for a in rec["aggregate"]["rows"][:200]])]
    if rec["samples"]:
        out += ["", "## First differences", "", md_table(["Type", "Key", "Column", "Expected", "Found"],
                                                          [[s["type"], "|".join(s["key"]), s.get("column", ""), s.get("expected", ""), s.get("found", "")]
                                                           for s in rec["samples"][:40]])]
    return "\n".join(out)


def qa_md(qa, res, test_fixture=False):
    wb = res.get("workbooks", [])
    out = [f"# Workbook QA report - week {qa['week_key']} ({qa['mode']} mode)", "", _banner(test_fixture),
           f"Overall: **{qa['result']}** (master freeze: {qa['freeze']})", "",
           md_table(["ID", "Check", "Status", "Detail"], [[c["id"], c["check"], c["status"], c["detail"]] for c in qa["checks"]]), "",
           "## Workbooks", "",
           md_table(["Consultant", "File", "Projects", "KPI rows", "Row set", "Notes"],
                    [[w["consultant"], w["file"], w["projects"], w["rows"], w["row_set"], "; ".join(w["notes"]) or "-"] for w in wb]), "",
           "## Read-back per workbook", "",
           md_table(["File", "Status", "Formula cells compared", "Changed", "Cached-value differences"],
                    [[r["file"], r["status"], r.get("formula_cells_checked"), r.get("formula_cells_changed"), r.get("cached_value_differences")]
                     for r in res.get("readback", [])])]
    if res.get("ambiguous_assignments"):
        out += ["", "## Ambiguous assignments (excluded - P&TS decision needed)", "", json.dumps(res["ambiguous_assignments"])]
    return "\n".join(out)


def consolidation_md(res):
    out = [f"# Week {res['week_key'] % 100} consolidation report", "",
           f"Result: **{res['result']}** - consolidated: **{len(res['consolidated'])}** workbook(s) - rejected: **{len(res['rejected'])}** - "
           f"cut-off: {res['cutoff']}", "",
           md_table(["Post-check on the consolidated data copy", "Count"], [[k.replace("_", " "), v] for k, v in res["post_checks"].items()]), "",
           "## Consolidated", "", "\n".join(f"- {f}" for f in res["consolidated"]) or "none", "",
           "## Rejected (not merged)", "",
           md_table(["File", "Reasons"], [[r["file"], "; ".join(r["errors"])] for r in res["rejected"]]) if res["rejected"] else "none", "",
           "## Workbook-level receipt and completeness", "",
           md_table(["Consultant", "File", "Received", "Projects", "KPI rows", "Values", "Required", "Completed", "Evidence req.",
                     "Evidence ref.", "Failing checks", "Readiness", "Cut-off status"],
                    [[s["Consultant_ID"], s["Workbook_File"], s["Workbook_Received"], s["Projects"], s["KPI_Rows"], s["Values_Entered"],
                      s["Required_Inputs"] or "n/a", s["Completed_Inputs"] or "n/a", s["Evidence_Required"] or "n/a",
                      s["Evidence_Referenced"] or "n/a", s["Validation_Checks_Failing"], s["Submission_Readiness"], s["Cutoff_Status"]]
                     for s in res["workbook_summary"]]), "",
           f"Register rows written: {res['register_rows']} (issues: {res['register_issues'] or 'none'}); evidence rows: {res['evidence_rows']} "
           f"(issues: {res['evidence_issues'] or 'none'}). Blank Required/Completed = input routing not approved (never shown as 0%)."]
    return "\n".join(out)
