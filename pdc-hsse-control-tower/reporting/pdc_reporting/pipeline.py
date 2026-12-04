"""End-to-end commands: build (freeze + generate + read back + reconstruct/issue + QA) and consolidate.

Two build modes, chosen from the data (never from a flag):
  * reconstruct - the target week exists in the consultant exports (e.g. W39): one workbook per consultant holding
                  exactly that consultant's source rows; the workbooks' exports are merged back by grain and the result
                  is reconciled field by field against the original exports;
  * issue       - the target week is new: blank workbooks are issued from the latest earlier week's structure and the
                  current assignment. No data is written: values arrive only with the returned workbooks (consolidate).
Output folders follow the release structure:
  01_Consultant_Workbooks/ 02_Governed_Entity_Master/ 03_Submission_and_Evidence/ 04_Consolidated_Exports/Data/
  05_Validation_and_Reconciliation/
The input data root is only read, never written.
"""
import ast
import collections
import json
import os
import re
import shutil
import zipfile

from . import (VERSION, contract as C, entities, history as H, inventory as INV, model, normcheck, readback,
               reconcile as REC, registers as REG, reports, sources, textio, workbook as WB)

DIRS = {"wb": "01_Consultant_Workbooks", "master": "02_Governed_Entity_Master", "sub": "03_Submission_and_Evidence",
        "exp": "04_Consolidated_Exports", "val": "05_Validation_and_Reconciliation"}
ABS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][A-Za-z0-9_]|(?<![A-Za-z0-9.])/(home|tmp|root|Users|mnt|var)/|\\\\[A-Za-z0-9]")
TEMPLATE_FILE = "PDC_Consultant_Reporting_Workbook_TEMPLATE_V3.0.xlsx"
ISSUE_LOG_COLUMNS = ["Consultant_ID", "Consultant_Name", "Reporting_Year", "Week_No", "Contract_No", "KPI_Rows", "Workbook_File",
                     "Workbook_SHA256", "Issue_Type", "Generator_Version"]
NA_ISSUE = "NOT APPLICABLE - issue mode (no data merged; values arrive with the returned workbooks)"


class BuildError(Exception):
    pass


def _dirs(out, keys=DIRS):
    d = {k: os.path.join(out, v) for k, v in DIRS.items()}
    for k in keys:
        os.makedirs(d[k], exist_ok=True)
    return d


def _week_tag(week_key):
    return f"W{week_key % 100:02d}"


# ============================================================================================ freeze
def freeze(ctx, out_master_dir, current=None):
    """Append-only freeze of projects_master.csv + integrity checks + stability probes.
    Writes the complete master folder (other files copied unchanged). Returns (report, frozen Master)."""
    rows = ctx.history.all_rows()
    projects = ctx.projects
    header, kept, appended = entities.freeze_rows(projects, ctx.master, current)
    os.makedirs(out_master_dir, exist_ok=True)
    for key, info in ctx.master.files.items():
        if key != "projects" and info["path"] and os.path.isfile(info["path"]):
            shutil.copyfile(info["path"], os.path.join(out_master_dir, info["file"]))
    fpath = os.path.join(out_master_dir, "projects_master.csv")
    textio.write_csv(fpath, header, kept + appended)
    frozen_master = entities.Master(out_master_dir, ctx.contract)

    rep = {"contracts_in_exports": len(projects), "rows_kept_verbatim": len(kept), "rows_appended": len(appended), "checks": []}

    def chk(name, ok, detail, severity="FAIL"):
        rep["checks"].append({"check": name, "status": "PASS" if ok else severity, "detail": detail})

    fz = textio.read_csv_dicts(fpath)[1]
    keys = [r["Contract_No"].strip() for r in fz]
    dup_c = sorted(k for k, n in collections.Counter(keys).items() if n > 1)
    chk("Contract uniqueness", not dup_c, f"{len(keys)} frozen contract(s); duplicates: {dup_c[:10] or 'none'}")
    names = [r["Project_Name"] for r in fz if r["Project_Name"]]
    dup_n = sorted(k for k, n in collections.Counter(names).items() if n > 1)
    chk("Project name uniqueness", not dup_n, f"{len(set(names))} distinct name(s); duplicates: {dup_n[:10] or 'none'}")
    unbound = sorted(c for c, p in projects.items() if p["Project_Name_Governed"] is None)
    chk("Catalogue binding integrity", not unbound, f"unbound contracts (reported, never frozen): {unbound[:10] or 'none'}")
    multi = {c: p["All_Consultant_IDs"] for c, p in projects.items() if p["Consultant_Assignment_Count"] > 1}
    chk("Consultant assignment history", True,
        f"{len(multi)} contract(s) reported by more than one consultant across weeks (assignment changes): "
        + ("; ".join(f"{c}: {', '.join(v)}" for c, v in sorted(multi.items())[:10]) or "none"), "INFO")
    per_week = collections.defaultdict(set)
    for r in rows:
        per_week[(H._t(r.get("Contract_No")).strip(), H.week_key_of(r))].add(H._t(r.get("Consultant_ID")).strip())
    dup_assign = sorted(f"{c} week {w}: {sorted(ids)}" for (c, w), ids in per_week.items() if len(ids) > 1)
    chk("Duplicate assignments (one contract, one week, several consultants)", not dup_assign, "; ".join(dup_assign[:10]) or "none")
    unknown = normcheck.unknown_identifiers(rows, ctx.master)
    chk("Unknown identifiers / missing master records", not any(unknown.values()), json.dumps(unknown))
    ctr_unmapped = sorted(c for c, p in projects.items() if p["Contractor_ID"] is None or p.get("Contractor_Full_Name") is None)
    chk("Contractor assignment integrity", not ctr_unmapped, f"contracts without a governed contractor: {ctr_unmapped[:10] or 'none'}")
    variants = sorted(c for c, p in projects.items() if p["Attribute_Variant_Count"] > 1)
    chk("Operation Area / Department / label consistency per contract", not variants,
        f"contracts exported with more than one area, department, project or contractor value: {variants[:10] or 'none'}", "WARN")
    company = [k for k, v in ctx.master.consultants.items() if v.get("Consultant_Company")]
    chk("Consultant company blank (no authoritative source)", not company,
        f"consultants with a company value: {company[:10] or 'none'}", "WARN")
    # ---- stability probes (in memory only - nothing is written)
    before = {c: p["Project_Name"] for c, p in projects.items()}
    after_freeze = entities.bind_projects(rows, frozen_master)
    shifted = sorted(c for c in before if after_freeze.get(c, {}).get("Project_Name") != before[c])
    chk("Freezing changes no displayed name", not shifted, f"{len(shifted)} name(s) changed by freezing: {shifted[:10] or 'none'}")
    first = sorted(projects)[0] if projects else ""
    last = sorted(projects)[-1] if projects else ""
    groups = sorted({(H._t(r.get("Operating_Area")), H._t(r.get("Department"))) for r in rows})
    probe_rows = list(rows)
    for i, (a, d) in enumerate(groups):     # '!' sorts before every contract number -> would shift every unfrozen slot
        probe_rows.append({"Contract_No": f"!STABILITY-PROBE-{i:03d}", "Operating_Area": a, "Department": d, "Consultant_ID": "PROBE",
                           "Project_Name": "probe", "Contractor_Name": "probe", "KPI_Code": "probe", "Reporting_Year": "2026", "Week_No": "1"})
    scen = {
        "new contract added in every Area x Department (sorting first)": probe_rows,
        "source file order reversed": list(reversed(rows)),
        "one contract removed from scope": [r for r in rows if H._t(r.get("Contract_No")) != first],
        "consultant assignment changed": [dict(r, Consultant_ID="PROBE") if H._t(r.get("Contract_No")) == first else r for r in rows],
        "contractor assignment changed": [dict(r, Contractor_Name="Probe Contractor Z") if H._t(r.get("Contract_No")) == last else r for r in rows],
        "new reporting week added": rows + [dict(r, Week_No="53") for r in rows[:50]],
    }
    probes = []
    for label, rr in scen.items():
        b = entities.bind_projects(rr, frozen_master)
        moved = sorted(c for c in before if c in b and b[c]["Project_Name"] != before[c])
        unfrozen = entities.bind_projects(rr, ctx.master)
        moved_unfrozen = sorted(c for c in before if c in unfrozen and unfrozen[c]["Project_Name"] != before[c])
        probes.append({"scenario": label, "names_changed_with_frozen_master": len(moved), "names_changed_without_freeze": len(moved_unfrozen)})
        chk(f"Stability: {label}", not moved, f"{len(moved)} existing name(s) changed with the frozen master "
                                                f"(without the freeze: {len(moved_unfrozen)})")
    rep["stability_probes"] = probes
    rep["binding_methods_after_freeze"] = dict(collections.Counter(p["Project_Binding_Method"].split(":")[0] for p in after_freeze.values()))
    rep["result"] = "PASS" if all(c["status"] in ("PASS", "INFO", "WARN") for c in rep["checks"]) else "FAIL"
    return rep, frozen_master


# ============================================================================================ build
def build(data_root, week_key, out, export_names="governed", master_folder=None, routing=None, structure_week=None,
          test_fixture=False, contract=None, evidence_slots_per_project=10):
    contract = contract or C.load()
    d = _dirs(out, ("wb", "master", "sub", "val"))
    inv = INV.inventory(data_root, contract, master_folder, routing)
    textio.write_json(os.path.join(d["val"], "source_inventory.json"), inv)
    textio.write_text(os.path.join(d["val"], "SOURCE_INVENTORY.md"), reports.inventory_md(inv))
    if inv["blocking"]:
        raise BuildError("required sources missing or invalid: " + "; ".join(inv["blocking"]))
    ctx = model.Context(data_root, contract, master_folder, routing, test_fixture)
    week = ctx.week(week_key)
    if week is None:
        raise BuildError(f"reporting week {week_key} is not in the submission calendar")
    mode = "reconstruct" if ctx.history.week_rows(week_key) else "issue"
    tag = _week_tag(week_key)
    res = {"week_key": week_key, "mode": mode, "export_names": export_names, "test_fixture": test_fixture, "generator_version": VERSION}

    # 1. assignment: consultants of the contract's latest week up to the target week (ambiguity reported, never resolved)
    cur = ctx.current_assignment(before=week_key if mode == "issue" else week_key + 1)
    ambiguous = sorted(c for c, (wk, ids) in cur.items() if len(ids) > 1)
    assignment = {c: ids[0] for c, (wk, ids) in cur.items() if len(ids) == 1}
    res["ambiguous_assignments"] = {c: cur[c][1] for c in ambiguous}

    # 2. freeze (append-only) -> 02 (and the portable data root in reconstruct mode)
    data_out = os.path.join(d["exp"], "Data")
    master_out = os.path.join(data_out, "master") if mode == "reconstruct" else d["master"]
    frz, frozen = freeze(ctx, master_out, {c: ids for c, (wk, ids) in cur.items()})
    if mode == "reconstruct":
        for fn in sorted(os.listdir(master_out)):
            shutil.copyfile(os.path.join(master_out, fn), os.path.join(d["master"], fn))
    textio.write_json(os.path.join(d["master"], "master_freeze_report.json"), frz)
    textio.write_text(os.path.join(d["master"], "MASTER_FREEZE_REPORT.md"), reports.freeze_md(frz, test_fixture))
    res["freeze"] = frz["result"]
    original_master = ctx.master
    ctx.master = frozen
    ctx.projects = entities.bind_projects(ctx.history.all_rows(), frozen)

    # 3. derivation method (verified against the history itself)
    textio.write_json(os.path.join(d["val"], "derivation_method_verification.json"), ctx.method.as_dict())

    # 4. workbooks
    if mode == "reconstruct":
        consultants = ctx.history.consultants_in_week(week_key)
    else:
        sw = structure_week or max([w for w in ctx.history.weeks() if w < week_key], default=None)
        in_sw = {H._t(r.get("Contract_No")).strip() for r in ctx.history.week_rows(sw)} if sw else set()
        consultants = sorted({cid for c, cid in assignment.items() if c in in_sw})
        structure_week = sw
        res["structure_week"] = sw
    specs = []
    for cid in consultants:
        sp = ctx.spec(week_key, cid, export_names, structure_week, assignment, evidence_slots_per_project=evidence_slots_per_project)
        if not sp["rows"]:
            continue
        WB.write(sp, os.path.join(d["wb"], sp["workbook_file"]))
        specs.append(sp)
    WB.write(model.template_spec(contract, ctx.master, ctx.kpi, ctx.calendar, ctx.method), os.path.join(d["wb"], TEMPLATE_FILE))
    files = {s["consultant"]["Consultant_ID"]: s["workbook_file"] for s in specs}
    res["workbooks"] = [{"consultant": s["consultant"]["Consultant_ID"], "file": s["workbook_file"], "rows": len(s["rows"]),
                         "projects": len(s["projects"]), "row_set": s["_mode"], "notes": s["_notes"]} for s in specs]

    # 5. read every workbook back: structure, formulas, cached values, export rows
    readbacks, new_rows_by = [], {}
    for s in specs:
        path = os.path.join(d["wb"], s["workbook_file"])
        rep, data = readback.read(path, contract)
        readbacks.append((rep, data, textio.sha256_file(path)))
        if data is not None:
            new_rows_by[s["consultant"]["Consultant_ID"]] = data["rows"]
    res["readback"] = [{k: v for k, v in rep.items() if k in ("file", "status", "errors", "checks", "formula_cells_checked",
                                                               "formula_cells_changed", "cached_value_differences", "export_rows")}
                       for rep, _, _ in readbacks]

    # 6. issue log (what was issued to whom)
    issue_rows = []
    issue_type = "Reconstructed from the source export" if mode == "reconstruct" else "Issued for data entry"
    for s, (rep, data, sha) in zip(specs, readbacks):
        per = collections.Counter(r["Contract_No"] for r in s["rows"])
        for p in s["projects"]:
            issue_rows.append([s["consultant"]["Consultant_ID"], s["consultant"]["Consultant_Name"], str(week_key // 100), str(week_key % 100),
                               p["Contract_No"], str(per[p["Contract_No"]]), s["workbook_file"], sha, issue_type, VERSION])
    textio.write_csv(os.path.join(d["sub"], f"{tag}_Workbook_Issue_Log.csv"), ISSUE_LOG_COLUMNS, issue_rows)
    textio.write_csv(os.path.join(d["sub"], "Evidence_Register_SCHEMA.csv"), REG.EVIDENCE_COLUMNS, [])
    textio.write_csv(os.path.join(d["sub"], "Submission_Register_SCHEMA.csv"),
                     [c["name"] for c in contract["submission_register"]["columns"]] + REG.AUDIT_COLUMNS, [])

    # 7. reconstruct: merge by grain (in place) -> portable data root, reconcile, emulate normalization
    rec = None
    reg_issues, ev_issues = [], []
    if mode == "reconstruct":
        out_cols = [c["name"] for c in contract["data_export"]["columns"]]
        add_cols = [c["name"] for c in contract["data_export"]["additive_columns"]] if export_names == "governed" else []
        relabel = None
        if export_names == "governed":
            def relabel(r):
                exp, ctr = REC.expected_labels(r, frozen, ctx.projects, "governed")
                exp["Contractor_ID"] = ctr
                return exp
        merged, mlog = H.merge_week(ctx.history, week_key, new_rows_by, out_cols, relabel, add_cols)
        for rel, (hdr, rows) in merged.items():
            textio.write_csv(os.path.join(data_out, rel), hdr, rows)
        for key in ("kpi_master", "governance"):
            src = sources.resolve(data_root, contract[key]["file"])
            dst = os.path.join(data_out, contract[key]["file"].replace("\\", "/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if src and not os.path.exists(dst):
                shutil.copyfile(src, dst)
        res["merge"] = mlog
        new_hist = H.History(data_out, contract)
        rec = REC.reconcile(ctx.history.all_rows(), new_hist.all_rows(), week_key, set(new_rows_by), frozen, ctx.projects, export_names, files)
        dpc = normcheck.dimproject_compare(ctx.history.all_rows(), original_master, new_hist.all_rows(), frozen)
        nck = normcheck.normalization_check(new_hist.all_rows(), frozen)
        dupe_grain, dupe_keys = new_hist.duplicate_grain(), new_hist.duplicate_record_keys()
        rheader, rrows, summary, evid = REG.build(readbacks, contract, week, "Reconstructed from source export - not a submission",
                                                 generator_version=VERSION)
        textio.write_csv(os.path.join(d["sub"], f"{tag}_Reporting_Completeness_RECONSTRUCTED.csv"), rheader, rrows)
        textio.write_csv(os.path.join(d["sub"], f"{tag}_Workbook_Summary_RECONSTRUCTED.csv"), REG.WORKBOOK_SUMMARY_COLUMNS, summary)
        reg_issues = REG.check_register(rheader, rrows, contract)
        ev_issues = REG.check_evidence(REG.EVIDENCE_COLUMNS, evid)
        textio.write_json(os.path.join(d["val"], "reconciliation.json"), rec)
        textio.write_text(os.path.join(d["val"], f"{tag}_RECONCILIATION_REPORT.md"), reports.reconciliation_md(rec, test_fixture))
    else:
        dpc = normcheck.dimproject_compare(ctx.history.all_rows(), original_master, ctx.history.all_rows(), frozen)
        nck = normcheck.normalization_check(ctx.history.all_rows(), frozen)
        dupe_grain, dupe_keys = ctx.history.duplicate_grain(), ctx.history.duplicate_record_keys()
    textio.write_json(os.path.join(d["val"], "normalization_emulation.json"), {"dimproject_before_after": dpc, "entity_normalization_check": nck})
    res["reconciliation"] = rec["result"] if rec else NA_ISSUE
    res["dimproject"], res["normalization"] = dpc["result"], nck["result"]

    # 8. QA
    qa = qa_checks(ctx, week_key, mode, consultants, ambiguous, specs, readbacks, rec, dpc, nck, frz,
                   dupe_grain, dupe_keys, reg_issues, ev_issues, out)
    textio.write_json(os.path.join(d["val"], "workbook_qa.json"), qa)
    textio.write_text(os.path.join(d["val"], f"{tag}_WORKBOOK_QA_REPORT.md"), reports.qa_md(qa, res, test_fixture))
    res["qa"] = {q["id"]: q["status"] for q in qa["checks"]}
    res["qa_result"] = qa["result"]
    textio.write_json(os.path.join(d["val"], "build_results.json"), res)
    return res


# ============================================================================================ consolidate returned workbooks
def consolidate(data_root, returned_dir, week_key, out, issue_log=None, receipt_log=None, contract=None):
    """Weekly cycle: validate returned workbooks, merge their exports by grain into a COPY of the data root, write the
    submission register (model contract) and the evidence register. Rejected workbooks are listed with the reason."""
    contract = contract or C.load()
    d = _dirs(out, ("sub", "val"))
    data_out = os.path.join(d["exp"], "Data")
    if os.path.exists(data_out):
        raise BuildError(f"output data folder already exists - use an empty --out folder ({DIRS['exp']}/Data)")
    ctx = model.Context(data_root, contract)
    week = ctx.week(week_key)
    if week is None:
        raise BuildError(f"reporting week {week_key} is not in the submission calendar")
    issued = None
    if issue_log:
        issued = collections.defaultdict(set)
        for r in textio.read_csv_dicts(issue_log)[1]:
            if H.week_key_of(r) == week_key:
                issued[r["Consultant_ID"].strip()].add(r["Contract_No"].strip())
    readbacks, rejected, new_rows_by, owner = [], [], {}, {}
    for fn in sorted(os.listdir(returned_dir)):
        if not fn.lower().endswith(".xlsx") or fn.startswith("~$"):
            continue
        p = os.path.join(returned_dir, fn)
        rep, data = readback.read(p, contract)
        if rep["status"] == "TEMPLATE":
            rejected.append({"file": fn, "errors": ["master template - not a consultant workbook"]})
            continue
        errs = list(rep["errors"]) if (data is None or rep["status"] != "OK") else []
        ctl = rep.get("control") or {}
        cid = str(ctl.get("Consultant_ID") or "")
        ok_read = data is not None
        if ok_read and int(ctl.get("Issued_Week_Key") or 0) != week_key:
            errs.append(f"issued for week {ctl.get('Issued_Week_Key')}, not {week_key}")
        if ok_read and ctx.master.consultant(cid) is None:
            errs.append(f"consultant {cid} is not in the governed master")
        if ok_read and rep.get("validation", {}).get("V07", {}).get("count"):
            errs.append("reporting week changed in the workbook (V07)")
        contracts = {str(x["Contract_No"]).strip() for x in rep.get("portfolio", [])}
        if ok_read and issued is not None and not contracts <= issued.get(cid, set()):
            errs.append(f"contracts not issued to {cid}: {sorted(contracts - issued.get(cid, set()))}")
        clash = sorted(c for c in contracts if c in owner and owner[c] != cid)
        if ok_read and clash:
            errs.append(f"contracts already consolidated for another consultant: {clash}")
        if ok_read and cid in new_rows_by:
            errs.append(f"second workbook for {cid} - only the first (by file name) is consolidated")
        if errs:
            rejected.append({"file": fn, "errors": errs})
            continue
        readbacks.append((rep, data, textio.sha256_file(p)))
        new_rows_by[cid] = data["rows"]
        for c in contracts:
            owner[c] = cid
    shutil.copytree(data_root, data_out)
    out_cols = [c["name"] for c in contract["data_export"]["columns"]]
    add_cols = [c["name"] for c in contract["data_export"]["additive_columns"]]
    merged, mlog = H.merge_week(ctx.history, week_key, new_rows_by, out_cols, None, add_cols)
    for rel, (hdr, rows) in merged.items():
        textio.write_csv(os.path.join(data_out, rel), hdr, rows)
    expected = {k: sorted(v) for k, v in issued.items()} if issued is not None else None
    rheader, rrows, summary, evid = REG.build(readbacks, contract, week, "Consolidated returned workbook",
                                             REG.load_receipt_log(receipt_log), expected, VERSION)
    reg_dir = os.path.join(data_out, contract["submission_register"]["folder"].replace("\\", "/"))
    reg_path = os.path.join(reg_dir, contract["submission_register"]["file_name"])
    refreshed = set(new_rows_by) | set(expected or {})
    keep = []
    for pr in sources.discover_registers(data_out, contract):
        for r in pr["rows"]:
            if H.week_key_of(r) == week_key and (r.get("Consultant_ID") or "").strip() in refreshed:
                continue                                    # replaced by this consolidation (never appended twice)
            keep.append([r.get(h, "") or "" for h in rheader])
        if os.path.abspath(pr["path"]) != os.path.abspath(reg_path):
            os.remove(pr["path"])                           # one register file in the output copy
    all_reg = sorted(keep + rrows, key=lambda r: (r[2], r[3].zfill(2), r[0], r[1]))
    textio.write_csv(reg_path, rheader, all_reg)
    textio.write_csv(os.path.join(d["sub"], f"{_week_tag(week_key)}_Workbook_Summary.csv"), REG.WORKBOOK_SUMMARY_COLUMNS, summary)
    ev_path = os.path.join(data_out, "source", "Evidence", "Evidence_Register.csv")
    ev_prev = textio.read_csv_raw(ev_path)[1] if os.path.isfile(ev_path) else []
    ev_keep = [r for r in ev_prev if not (r[4] == str(week_key // 100) and r[5] == str(week_key % 100) and r[1] in new_rows_by)]
    textio.write_csv(ev_path, REG.EVIDENCE_COLUMNS, ev_keep + evid)
    # ---- post-checks on the output copy
    new_hist = H.History(data_out, contract)

    def replaced(k):
        return k[0] in new_rows_by and k[3] is not None and k[4] is not None and k[3] * 100 + k[4] == week_key

    orig = {H.grain_key(r): r for r in ctx.history.all_rows()}
    newg = collections.defaultdict(list)
    for r in new_hist.all_rows():
        newg[H.grain_key(r)].append(r)
    lost = [k for k in orig if not replaced(k) and k not in newg]
    changed = [k for k, r in orig.items() if not replaced(k) and k in newg
               and any(H._t(r.get(c)) != H._t(newg[k][0].get(c)) for c in out_cols)]
    wb_rows = {H.grain_key(r): r for rows in new_rows_by.values() for r in rows}
    not_written = [k for k, r in wb_rows.items() if k not in newg or any(H._t(r.get(c)) != H._t(newg[k][0].get(c)) for c in out_cols)]
    res = {"week_key": week_key, "consolidated": [r["file"] for r, _, _ in readbacks], "rejected": rejected, "merge": mlog,
           "post_checks": {"duplicate_grain": len(new_hist.duplicate_grain()), "duplicate_record_keys": len(new_hist.duplicate_record_keys()),
                           "other_rows_lost": len(lost), "other_rows_changed": len(changed),
                           "workbook_rows_not_written_exactly": len(not_written)},
           "register_rows": len(all_reg), "register_issues": REG.check_register(rheader, all_reg, contract),
           "evidence_rows": len(ev_keep) + len(evid), "evidence_issues": REG.check_evidence(REG.EVIDENCE_COLUMNS, ev_keep + evid),
           "cutoff": REG.cutoff_status(week.get("Submission_Deadline"), None),
           "workbook_summary": [dict(zip(REG.WORKBOOK_SUMMARY_COLUMNS, s)) for s in summary]}
    pc = res["post_checks"]
    res["result"] = "PASS" if (not any(pc.values()) and not res["register_issues"] and not res["evidence_issues"]) else "FAIL"
    textio.write_json(os.path.join(d["val"], "consolidation_results.json"), res)
    textio.write_text(os.path.join(d["val"], f"{_week_tag(week_key)}_CONSOLIDATION_REPORT.md"), reports.consolidation_md(res))
    return res


# ============================================================================================ QA (the 20 checks of the brief)
def qa_checks(ctx, week_key, mode, consultants, ambiguous, specs, readbacks, rec, dpc, nck, frz, dupe_grain, dupe_keys,
              reg_issues, ev_issues, out):
    checks = []

    def add(i, name, status, detail):
        checks.append({"id": f"Q{i:02d}", "check": name, "status": status, "detail": detail})

    reps = [r for r, _, _ in readbacks]
    n_wb = len(specs)
    add(1, "Workbook count", "PASS" if n_wb and n_wb == len(consultants) else "FAIL",
        f"{n_wb} workbook(s) for {len(consultants)} consultant(s) with {'records in' if mode == 'reconstruct' else 'contracts assigned for'} "
        f"week {week_key} (reference expectation from the brief: 20 - not a verified fact)")
    ids = list(ctx.master.consultants)
    wb_ids = [s["consultant"]["Consultant_ID"] for s in specs]
    ok2 = len(set(ids)) == len(ids) and len(set(wb_ids)) == len(wb_ids)
    add(2, "Consultant ID uniqueness", "PASS" if ok2 else "FAIL", f"{len(ids)} master ID(s), {len(wb_ids)} workbook ID(s)"
        + ("" if ok2 else f"; duplicated: {sorted(k for k, n in collections.Counter(wb_ids).items() if n > 1)}"))
    owner = collections.defaultdict(list)
    for s in specs:
        for p in s["projects"]:
            owner[p["Contract_No"]].append(s["consultant"]["Consultant_ID"])
    multi = {c: v for c, v in owner.items() if len(v) > 1}
    add(3, "Contract assignment uniqueness", "PASS" if not multi and not ambiguous else "FAIL",
        f"{len(owner)} contract(s) in workbooks; in more than one workbook: {list(multi)[:10] or 'none'}; "
        f"ambiguous latest-week assignment (excluded, P&TS decision needed): {ambiguous[:10] or 'none'}")
    unm = [p["Contract_No"] for s in specs for p in s["projects"] if not p["Contractor_ID"]]
    add(4, "Contractor mapping integrity", "PASS" if not unm else "FAIL", f"contracts without a governed Contractor_ID: {unm[:10] or 'none'}")
    frozen = {r["Contract_No"].strip(): r for r in ctx.master.frozen.values()}
    name_bad = [p["Contract_No"] for s in specs for p in s["projects"]
                if frozen.get(p["Contract_No"].strip(), {}).get("Project_Name") != p["Project_Name"]]
    add(5, "Project name consistency (workbook = frozen master = model binding)", "PASS" if not name_bad and dpc["result"] == "PASS" else "FAIL",
        f"workbook vs frozen master differences: {name_bad[:10] or 'none'}; model binding before/after (emulated): {dpc['result']}")
    ent_bad = []
    for s in specs:
        m = ctx.master.consultant(s["consultant"]["Consultant_ID"])
        if not m or m["Consultant_Name"] != s["consultant"]["Consultant_Name"]:
            ent_bad.append(s["consultant"]["Consultant_ID"])
        for p in s["projects"]:
            cm = ctx.master.contractors.get((p["Contractor_ID"] or "").upper())
            if not cm or cm["Contractor_Display_Name"] != p["Contractor"]:
                ent_bad.append(p["Contract_No"])
    add(6, "Entity master consistency (names = governed master)", "PASS" if not ent_bad and nck["result"] == "PASS" else "FAIL",
        f"mismatches: {ent_bad[:10] or 'none'}; emulated Entity_Normalization_Check: {nck['result']}")
    for i, key, name in ((7, "required_worksheets", "Required worksheet existence"), (8, "required_tables", "Required Excel table and name existence"),
                         (9, "export_schema", "Export schema compatibility"), (13, "formula_preservation", "Formula preservation"),
                         (14, "validation_rules", "Excel validation rules present")):
        bad = [r["file"] for r in reps if r["checks"].get(key) != "PASS" or (key == "required_tables" and r["checks"].get("required_names") != "PASS")]
        extra = f"; {sum(r.get('formula_cells_checked', 0) for r in reps)} formula cell(s) compared" if key == "formula_preservation" else ""
        add(i, name, "PASS" if reps and not bad else "FAIL", f"{len(reps)} workbook(s) read back; failing: {bad[:10] or 'none'}{extra}")
    v04 = sum(r["validation"]["V04"]["count"] for r in reps if "validation" in r)
    add(10, "KPI code validity", "PASS" if reps and v04 == 0 else "FAIL", f"{v04} row(s) with a KPI code not in the KPI master")
    v07 = sum(r["validation"]["V07"]["count"] for r in reps if "validation" in r)
    add(11, "Reporting week validity", "PASS" if reps and v07 == 0 else "FAIL", f"week {week_key} is in the calendar; {v07} workbook week issue(s)")
    v03 = sum(r["validation"]["V03"]["count"] + r["validation"]["V12"]["count"] for r in reps if "validation" in r)
    add(12, "Duplicate fact keys", "PASS" if not dupe_grain and not dupe_keys and v03 == 0 else "FAIL",
        f"{'consolidated exports' if mode == 'reconstruct' else 'source exports'}: duplicate grain keys {len(dupe_grain)}, "
        f"duplicate Record_Keys {len(dupe_keys)}; workbook duplicates (V03+V12): {v03}")
    if rec:
        r = rec["result"]
        add(15, "Missing-value preservation", r["missing_value_preservation"], json.dumps(rec["missing_values"]))
        add(16, "Historical data preservation", r["historical_preservation"], json.dumps(rec["history"]))
        ok17 = all(r[k] == "PASS" for k in ("target_week_business_values", "target_week_derived_values", "aggregate", "entity_labels", "lineage"))
        add(17, f"Week {week_key % 100} value reconciliation", "PASS" if ok17 else
            ("NOT TESTED" if str(r["target_week_business_values"]).startswith("NOT TESTED") else "FAIL"),
            f"business {r['target_week_business_values']}, derived {r['target_week_derived_values']}, aggregate {r['aggregate']}, "
            f"labels {r['entity_labels']}, lineage {r['lineage']}; {json.dumps(rec['target'])}")
        add(18, "Submission register compatibility", "PASS" if not reg_issues else "FAIL",
            "; ".join(reg_issues[:10]) or "reconstructed completeness file matches the register schema, grain and types")
        add(19, "Evidence register compatibility", "PASS" if not ev_issues else "FAIL",
            "; ".join(ev_issues[:10]) or "schema matches; no consultant-set verification")
    else:
        pre = sum(1 for s in specs for x in s["rows"] if x["Actual_Value"] is not None)
        add(15, "Missing-value preservation", "PASS" if pre == 0 else "FAIL",
            f"issued workbooks carry no pre-filled value ({pre} pre-filled); {NA_ISSUE}")
        add(16, "Historical data preservation", "NOT APPLICABLE", NA_ISSUE)
        add(17, f"Week {week_key % 100} value reconciliation", "NOT APPLICABLE", NA_ISSUE)
        add(18, "Submission register compatibility", "NOT APPLICABLE", "the register is written by consolidate from returned workbooks")
        add(19, "Evidence register compatibility", "NOT APPLICABLE", "the evidence register is written by consolidate from returned workbooks")
    hits = portability_scan(out)
    add(20, "Source path portability", "PASS" if not hits else "FAIL",
        f"absolute or machine-specific paths: {hits[:10]}" if hits else "no absolute or machine-specific path in any generated file")
    checks.sort(key=lambda c: c["id"])
    return {"week_key": week_key, "mode": mode, "checks": checks, "freeze": frz["result"],
            "result": "PASS" if all(c["status"] in ("PASS", "NOT APPLICABLE") for c in checks) and frz["result"] == "PASS" else "FAIL"}


def _decoded_strings(p, low):
    """String values of a JSON file (decoded) or the string literals of a Python file (decoded); None if unparsable.
    Escaped back-slashes of relative paths are decoded first, so they are never mistaken for a UNC prefix."""
    try:
        text = open(p, encoding="utf-8-sig").read()
        if low.endswith(".json"):
            out, stack = [], [json.loads(text)]
            while stack:
                o = stack.pop()
                if isinstance(o, dict):
                    out += [k for k in o]
                    stack += list(o.values())
                elif isinstance(o, list):
                    stack += o
                elif isinstance(o, str):
                    out.append(o)
            return out
        return [n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    except (ValueError, SyntaxError, UnicodeDecodeError):
        return None


def portability_scan(folder):
    """Absolute / machine-specific paths in any generated text file, Python file or inside any workbook part."""
    hits = []
    for dirpath, dirnames, files in os.walk(folder):
        dirnames.sort()
        for fn in sorted(files):
            p = os.path.join(dirpath, fn)
            low = fn.lower()
            strings = _decoded_strings(p, low) if low.endswith((".json", ".py")) else None
            if strings is not None:
                for s in strings:
                    m = ABS_PATH.search(s)
                    if m:
                        hits.append(f"{textio.relpath(p, folder)}: ...{s[max(0, m.start() - 20):m.end() + 20]!r}")
                        break
            elif low.endswith((".csv", ".json", ".md", ".txt", ".py")):
                try:
                    text = open(p, encoding="utf-8-sig").read()
                except UnicodeDecodeError:
                    continue
                m = ABS_PATH.search(text)
                if m:
                    hits.append(f"{textio.relpath(p, folder)}: ...{text[max(0, m.start() - 20):m.end() + 20]!r}")
            elif low.endswith(".xlsx"):
                with zipfile.ZipFile(p) as z:
                    for n in sorted(z.namelist()):
                        if n.endswith((".xml", ".rels")) and ABS_PATH.search(z.read(n).decode("utf-8", "replace")):
                            hits.append(f"{textio.relpath(p, folder)}::{n}")
                            break
    return hits


# ============================================================================================ manifest
def manifest(folder, name, status, extra=None):
    files = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames.sort()
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            rel = textio.relpath(p, folder)
            if rel == "RELEASE_MANIFEST.json":
                continue
            files.append({"path": rel, "bytes": os.path.getsize(p), "sha256": textio.sha256_file(p)})
    m = {"package": name, "status": status, "generator_version": VERSION, "files": files, **(extra or {})}
    textio.write_json(os.path.join(folder, "RELEASE_MANIFEST.json"), m)
    return m
