"""Self-test of the whole package on the synthetic TEST FIXTURE (never on PDC data).

Scenarios (S) prove each mechanism works; negative controls (N) prove each safeguard actually catches the fault it
exists for. A control PASSES when the fault is detected / refused. Results: selftest_results.json + SELFTEST_REPORT.md.
"""
import os
import platform
import re
import shutil
import zipfile

import openpyxl
import xlsxwriter

from . import (VERSION, contract as C, fixture, history as H, inventory as INV, kpis as K, layout as L, model, pipeline,
               readback, recalc, registers as REG, textio, workbook as WB)
from .textio import md_table

MARKER = "SELFTEST_WORKSPACE.txt"


# ----------------------------------------------------------------------------- helpers
def _tree(folder):
    out = {}
    for dirpath, dirnames, files in os.walk(folder):
        dirnames.sort()
        for fn in sorted(files):
            p = os.path.join(dirpath, fn)
            out[textio.relpath(p, folder)] = textio.sha256_file(p)
    return out


def _tree_diff(a, b):
    ta, tb = _tree(a), _tree(b)
    return sorted(k for k in set(ta) | set(tb) if ta.get(k) != tb.get(k))


def _sheet_part(path, sheet_name):
    with zipfile.ZipFile(path) as z:
        wbx = z.read("xl/workbook.xml").decode("utf-8")
        rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    rid = re.search(r'<sheet [^>]*name="' + re.escape(sheet_name) + r'"[^>]*r:id="([^"]+)"', wbx).group(1)
    target = re.search(r'<Relationship [^>]*Id="' + rid + r'"[^>]*Target="([^"]+)"', rels)
    if target is None:
        target = re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="' + rid + '"', rels)
    t = target.group(1).lstrip("/")
    return t if t.startswith("xl/") else "xl/" + t


def _patch(src, dst, part, fn):
    """Copy a workbook, transforming one XML part with fn(text) -> text (no Excel, no openpyxl round trip)."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == part:
                data = fn(data.decode("utf-8")).encode("utf-8")
            zout.writestr(item, data)


def _set_value(cell, value):
    """XML transform: give a plain (input) cell a new numeric value, keeping every cached formula value as it is."""
    def fn(text):
        m = re.search(r'<c r="' + cell + r'"([^>]*)>(.*?)</c>', text)
        assert m and "<f>" not in m.group(2), f"{cell} is not a plain value cell"
        attrs = re.sub(r'\st="[^"]*"', "", m.group(1))
        return text[:m.start()] + f'<c r="{cell}"{attrs}><v>{value}</v></c>' + text[m.end():]
    return fn


def _hardcode(cell, value):
    """XML transform: replace a formula cell by a typed-in constant (what overwriting a calculated cell does)."""
    def fn(text):
        m = re.search(r'<c r="' + cell + r'"([^>]*)><f>.*?</f>.*?</c>', text)
        assert m, f"{cell} is not a formula cell"
        attrs = re.sub(r'\st="[^"]*"', "", m.group(1))
        return text[:m.start()] + f'<c r="{cell}"{attrs}><v>{value}</v></c>' + text[m.end():]
    return fn


def _plant(cell, value):
    """XML transform: keep the formula, replace only its cached value (a stale / wrong stored result)."""
    def fn(text):
        m = re.search(r'(<c r="' + cell + r'"[^>]*><f>[^<]*</f><v>)([^<]*)(</v></c>)', text)
        assert m, f"{cell} has no cached numeric formula value"
        return text[:m.start()] + m.group(1) + value + m.group(3) + text[m.end():]
    return fn


def _edit_csv(path, fn):
    header, rows, _ = textio.read_csv_raw(path)
    rows = fn(header, rows)
    textio.write_csv(path, header, rows)


def _copy_root(src, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return dst


def _fill(data_root, week_key, out_dir, contract):
    """'Consultants' fill the issued workbooks: same spec as the issue build, inputs typed in (the generator writes
    the values Excel would store after recalculation - proven separately by the LibreOffice check)."""
    os.makedirs(out_dir, exist_ok=True)
    ctx = model.Context(data_root, contract, test_fixture=True)
    cur = ctx.current_assignment(before=week_key)
    assignment = {c: ids[0] for c, (wk, ids) in cur.items() if len(ids) == 1}
    sw = max(w for w in ctx.history.weeks() if w < week_key)
    in_sw = {H._t(r.get("Contract_No")).strip() for r in ctx.history.week_rows(sw)}
    paths = []
    for cid in sorted({cid for c, cid in assignment.items() if c in in_sw}):
        sp = ctx.spec(week_key, cid, "governed", sw, assignment)
        fixture.filled_values(sp, week_key % 100)
        p = os.path.join(out_dir, sp["workbook_file"])
        WB.write(sp, p)
        paths.append(p)
    return paths


# ----------------------------------------------------------------------------- the run
def run(out, contract=None, libreoffice=True):
    contract = contract or C.load()
    if os.path.isdir(out) and os.listdir(out):
        if not os.path.isfile(os.path.join(out, MARKER)):
            raise pipeline.BuildError(f"{out} is not empty and is not a self-test folder - choose an empty folder")
        shutil.rmtree(out)
    ws = os.path.join(out, "workspace")
    os.makedirs(ws, exist_ok=True)
    textio.write_text(os.path.join(out, MARKER), "pdc_reporting self-test folder (TEST FIXTURE only) - safe to delete.\n")
    T = []

    def rec(tid, name, expectation, observed, ok):
        T.append({"id": tid, "test": name, "expectation": expectation, "observed": observed,
                  "status": ok if isinstance(ok, str) else ("PASS" if ok else "FAIL")})

    def p(*parts):
        return os.path.join(ws, *parts)

    root = p("fixture_data_root")
    fx = fixture.build(root, contract)
    W39, W40 = 202639, 202640

    # S00 - the GENERATOR_READY path: no sources -> missing-input list, no build
    os.makedirs(p("empty_data_root"), exist_ok=True)
    inv = INV.inventory(p("empty_data_root"), contract)
    try:
        pipeline.build(p("empty_data_root"), W39, p("run_empty"), contract=contract)
        refused = False
    except pipeline.BuildError:
        refused = True
    rec("S00", "No sources supplied", "every required source listed as MISSING; build refuses (no PASS without sources)",
        f"{len(inv['blocking'])} blocking input(s); build refused: {refused}", refused and len(inv["blocking"]) >= 10)

    # S01 - reconstruct W39
    r39 = pipeline.build(root, W39, p("w39"), test_fixture=True, contract=contract)
    rec("S01", "W39 reconstruct: workbooks -> exports -> reconciliation", "all 20 QA checks PASS; every reconciliation test PASS",
        f"QA {r39['qa_result']}; reconciliation {r39['reconciliation']}; freeze {r39['freeze']}",
        r39["qa_result"] == "PASS" and all(v == "PASS" for v in r39["reconciliation"].values()))

    # S02 - determinism
    pipeline.build(root, W39, p("w39_repeat"), test_fixture=True, contract=contract)
    diff = _tree_diff(p("w39"), p("w39_repeat"))
    rec("S02", "Deterministic generation", "a second run on the same inputs produces byte-identical files (workbooks included)",
        f"{len(_tree(p('w39')))} file(s) compared, {len(diff)} different: {diff[:5]}", not diff)

    # S03 - idempotence: re-running W39 on its own output is a fixed point
    d39 = p("w39", "04_Consolidated_Exports", "Data")
    r39b = pipeline.build(d39, W39, p("w39_rerun"), test_fixture=True, contract=contract)
    diff = _tree_diff(os.path.join(d39, "source"), p("w39_rerun", "04_Consolidated_Exports", "Data", "source"))
    diff += _tree_diff(os.path.join(d39, "master"), p("w39_rerun", "04_Consolidated_Exports", "Data", "master"))
    rec("S03", "Idempotent week replacement (no duplicates, no loss)", "W39 rebuilt from the consolidated data changes no file",
        f"QA {r39b['qa_result']}; rows replaced {r39b['merge']['replaced_rows']} = inserted {r39b['merge']['inserted_rows']}; "
        f"changed files: {diff[:5] or 'none'}", not diff and r39b["qa_result"] == "PASS")

    # S04 - issue W40 (new week, assignment change TEST-C-003: TST-01 -> TST-02 in W39)
    r40 = pipeline.build(d39, W40, p("w40_issue"), test_fixture=True, contract=contract)
    owners = {w["consultant"]: w for w in r40["workbooks"]}
    log = textio.read_csv_dicts(p("w40_issue", "03_Submission_and_Evidence", "W40_Workbook_Issue_Log.csv"))[1]
    c003 = sorted({r["Consultant_ID"] for r in log if r["Contract_No"] == "TEST-C-003"})
    no_data = not os.path.exists(p("w40_issue", "04_Consolidated_Exports"))
    rec("S04", "W40 issue: blank workbooks, current assignment", "QA PASS; no value pre-filled; no data written; TEST-C-003 issued to TST-02 only",
        f"mode {r40['mode']}; QA {r40['qa_result']}; workbooks {sorted(owners)}; TEST-C-003 -> {c003}; data folder written: {not no_data}",
        r40["mode"] == "issue" and r40["qa_result"] == "PASS" and c003 == ["TST-02"] and no_data)

    # S05 - returned workbooks -> consolidate
    issue_log = p("w40_issue", "03_Submission_and_Evidence", "W40_Workbook_Issue_Log.csv")
    filled = _fill(d39, W40, p("returned_w40"), contract)
    c40 = pipeline.consolidate(d39, p("returned_w40"), W40, p("w40_cons"), issue_log=issue_log, contract=contract)
    reg = textio.read_csv_dicts(p("w40_cons", "04_Consolidated_Exports", "Data", "source", "Consultants", "Submission_Register.csv"))[1]
    reg40 = [r for r in reg if r["Week_No"] == "40"]
    ev = textio.read_csv_dicts(p("w40_cons", "04_Consolidated_Exports", "Data", "source", "Evidence", "Evidence_Register.csv"))[1]
    hist = H.History(p("w40_cons", "04_Consolidated_Exports", "Data"), contract)
    rec("S05", "W40 consolidation of returned workbooks", "3 consolidated, 0 rejected; history kept; 8 register rows received; "
        "Required/Completed blank (routing pending); evidence rows marked SYNTHETIC; cut-off pending",
        f"result {c40['result']}; consolidated {len(c40['consolidated'])}; rejected {len(c40['rejected'])}; post-checks {c40['post_checks']}; "
        f"register W40 rows {len(reg40)} received {sorted({r['Workbook_Received'] for r in reg40})} required {sorted({r['Required_Inputs'] for r in reg40})}; "
        f"evidence {len(ev)} ({sorted({r['Record_Type'] for r in ev})}); weeks now {hist.weeks()}; cut-off: {c40['cutoff']}",
        c40["result"] == "PASS" and len(c40["consolidated"]) == 3 and not c40["rejected"] and len(reg40) == 8
        and {r["Workbook_Received"] for r in reg40} == {"Y"} and {r["Required_Inputs"] for r in reg40} == {""}
        and len(ev) == 8 and {r["Record_Type"] for r in ev} == {"SYNTHETIC - illustrative only"}
        and hist.weeks() == [202637, 202638, 202639, 202640] and c40["cutoff"] == WB.NO_CUTOFF)

    # S06 - consolidation is idempotent (same workbooks again on the consolidated data)
    c40b = pipeline.consolidate(p("w40_cons", "04_Consolidated_Exports", "Data"), p("returned_w40"), W40, p("w40_cons_again"),
                                issue_log=issue_log, contract=contract)
    diff = _tree_diff(p("w40_cons", "04_Consolidated_Exports", "Data"), p("w40_cons_again", "04_Consolidated_Exports", "Data"))
    rec("S06", "Re-submission replaces, never duplicates", "consolidating the same workbooks again changes no file",
        f"result {c40b['result']}; changed files: {diff[:5] or 'none'}", not diff and c40b["result"] == "PASS")

    # S07 - approved routing (fixture-only approvals) -> completeness measures
    rr = _copy_root(d39, p("routing_root"))
    textio.write_csv(os.path.join(rr, "master", K.ROUTING_FILE), K.ROUTING_COLUMNS, fixture.ROUTING_ROWS)
    r40r = pipeline.build(rr, W40, p("w40r_issue"), test_fixture=True, contract=contract)
    filled_r = _fill(rr, W40, p("returned_w40r"), contract)
    c40r = pipeline.consolidate(rr, p("returned_w40r"), W40, p("w40r_cons"),
                                issue_log=p("w40r_issue", "03_Submission_and_Evidence", "W40_Workbook_Issue_Log.csv"), contract=contract)
    summ = c40r["workbook_summary"]
    _, data_r = readback.read(filled_r[0], contract)
    routes = {}
    for x in data_r["inputs"]:
        routes.setdefault(x["KPI_Code"], set()).add(x["Input_Route"])
    ok7 = (c40r["result"] == "PASS" and all(s["Required_Inputs"] not in ("", "0") for s in summ)
           and all(int(s["Completed_Inputs"]) <= int(s["Required_Inputs"]) for s in summ)
           and routes.get("TK07") == {"Central source"} and r40r["qa_result"] == "PASS")
    rec("S07", "Approved routing -> KPI and evidence completeness", "Required/Completed populated only from approved routes; "
        "central KPI not consultant-entered; scope rule applied",
        f"result {c40r['result']}; per workbook (required/completed/evidence req/ref/readiness): "
        + "; ".join(f"{s['Consultant_ID']} {s['Required_Inputs']}/{s['Completed_Inputs']}/{s['Evidence_Required']}/{s['Evidence_Referenced']}/"
                    f"{s['Submission_Readiness']}" for s in summ) + f"; TST-01 routes {dict((k, sorted(v)) for k, v in sorted(routes.items()))}", ok7)

    # negative controls on the consolidation (each in its own folder)
    good = {os.path.basename(x).split("_")[0]: x for x in filled}

    def neg_consolidate(tid, name, files, expect_file, expect_text, log=issue_log):
        d = p(f"neg_{tid}")
        os.makedirs(d, exist_ok=True)
        for src, dst_name, transform in files:
            dst = os.path.join(d, dst_name)
            if transform is None:
                shutil.copyfile(src, dst)
            else:
                part, fn = transform
                _patch(src, dst, _sheet_part(src, part), fn)
        res = pipeline.consolidate(d39, d, W40, p(f"neg_{tid}_out"), issue_log=log, contract=contract)
        hit = [r for r in res["rejected"] if r["file"] == expect_file and any(expect_text in e for e in r["errors"])]
        rec(tid, name, f"'{expect_file}' rejected ({expect_text})",
            f"rejected: {[(r['file'], r['errors'][:2]) for r in res['rejected']]}", bool(hit))

    f01 = os.path.basename(good["TST-01"])
    kcol = L.K["Actual_Value"]
    hdr = [c["name"] for c in contract["data_export"]["columns"]] + [c["name"] for c in contract["data_export"]["additive_columns"]]
    xcol = openpyxl.utils.get_column_letter(hdr.index("KPI_Value") + 1)
    neg_consolidate("N01", "Calculated cell overwritten with a typed value", [(good["TST-01"], f01, ("Data_Export", _hardcode(f"{xcol}2", "999")))],
                    f01, "formula_preservation")
    neg_consolidate("N02", "Input changed but workbook not recalculated (stale stored values)",
                    [(good["TST-01"], f01, ("KPI_Input", _set_value(f"{kcol}{L.FIRST_ROW}", "123456")))], f01, "cached_values")
    w39_wb = [x for x in os.listdir(p("w39", "01_Consultant_Workbooks")) if x.startswith("TST-01")][0]
    neg_consolidate("N03", "Workbook of another week submitted", [(p("w39", "01_Consultant_Workbooks", w39_wb), w39_wb, None)],
                    w39_wb, "issued for week 202639")
    neg_consolidate("N04", "Two workbooks for one consultant", [(good["TST-01"], f01, None), (good["TST-01"], "TST-01_zz_resubmitted.xlsx", None)],
                    "TST-01_zz_resubmitted.xlsx", "second workbook")
    bad_log = p("issue_log_without_TST-03.csv")
    hdr_l, rows_l, _ = textio.read_csv_raw(issue_log)
    textio.write_csv(bad_log, hdr_l, [r for r in rows_l if r[0] != "TST-03"])
    f03 = os.path.basename(good["TST-03"])
    neg_consolidate("N05", "Workbook with contracts not issued to the consultant", [(good["TST-03"], f03, None)], f03, "contracts not issued",
                    log=bad_log)
    neg_consolidate("N06", "Reporting week changed inside the workbook",
                    [(good["TST-01"], f01, ("Overview", _set_value("C13", "202641")))], f01, "V07")

    # negative controls on the build (mutated copies of the fixture)
    def neg_build(tid, name, mutate, check, expectation, week=W39):
        r = _copy_root(root, p(f"neg_{tid}_root"))
        mutate(r)
        try:
            res = pipeline.build(r, week, p(f"neg_{tid}_out"), test_fixture=True, contract=contract)
            ok, obs = check(res)
        except pipeline.BuildError as e:
            ok, obs = check(e)
        rec(tid, name, expectation, obs, ok)

    def exports(r, cid):
        return os.path.join(r, "source", "Consultants", cid, "Data_Export.csv")

    def dup_row(r):
        _edit_csv(exports(r, "TST-01"), lambda h, rows: rows + [next(x for x in rows if x[h.index("Week_No")] == "39")])
    neg_build("N07", "Duplicate source record (same grain twice)", dup_row,
              lambda res: (res["qa"]["Q12"] == "FAIL" and res["qa_result"] == "FAIL", f"Q12 {res['qa']['Q12']}; QA {res['qa_result']}"),
              "Q12 duplicate fact keys FAIL; overall QA FAIL")

    def text_value(r):
        def fn(h, rows):
            i = next(n for n, x in enumerate(rows) if x[h.index("Week_No")] == "39" and x[h.index("KPI_Value")] != "")
            rows[i][h.index("KPI_Value")] = "n/a"
            return rows
        _edit_csv(exports(r, "TST-01"), fn)
    neg_build("N08", "Non-numeric KPI value in the source", text_value,
              lambda res: (res["reconciliation"]["target_week_business_values"] == "FAIL" and res["reconciliation"]["missing_value_preservation"] == "FAIL",
                           f"reconciliation {res['reconciliation']}"), "the change is detected: business values FAIL and missing-value preservation FAIL")

    def unknown_consultant(r):
        def fn(h, rows):
            rows[0][h.index("Consultant_ID")] = "TST-99"
            return rows
        _edit_csv(exports(r, "TST-01"), fn)
    neg_build("N09", "Consultant ID not in the governed master", unknown_consultant,
              lambda res: (res["freeze"] == "FAIL" and res["qa_result"] == "FAIL", f"freeze {res['freeze']}; QA {res['qa_result']}"),
              "master freeze FAIL (unknown identifier); overall QA FAIL")

    def double_assignment(r):
        def fn(h, rows):
            i = next(n for n, x in enumerate(rows) if x[h.index("Week_No")] == "39" and x[h.index("Contract_No")] == "TEST-C-001")
            rows[i][h.index("Consultant_ID")] = "TST-02"
            return rows
        _edit_csv(exports(r, "TST-01"), fn)
    neg_build("N10", "One contract reported by two consultants in the same week", double_assignment,
              lambda res: (res["freeze"] == "FAIL" and res["qa"]["Q03"] == "FAIL", f"freeze {res['freeze']}; Q03 {res['qa']['Q03']}"),
              "freeze FAIL (duplicate assignment); Q03 FAIL")

    def no_kpi_master(r):
        os.remove(os.path.join(r, "source", "PDC_KPI_Dashboard_DEMO.xlsx"))
    neg_build("N11", "Required source missing (KPI master)", no_kpi_master,
              lambda e: (isinstance(e, pipeline.BuildError), f"{type(e).__name__}: {str(e)[:120]}"), "build refused with the missing input named")
    neg_build("N12", "Reporting week not in the calendar", lambda r: None,
              lambda e: (isinstance(e, pipeline.BuildError) and "calendar" in str(e), f"{type(e).__name__}: {str(e)[:120]}"),
              "build refused", week=202650)

    # unit-level negative controls
    rh = [c["name"] for c in contract["submission_register"]["columns"]] + REG.AUDIT_COLUMNS
    row = {h: "" for h in rh}
    row.update(Consultant_ID="TST-01", Contract_No="TEST-C-001", Reporting_Year="2026", Week_No="40", Workbook_Received="maybe")
    issues = REG.check_register(rh, [[row[h] for h in rh], [row[h] for h in rh]], contract)
    rec("N13", "Register value the model cannot read / duplicate register grain", "both issues reported", "; ".join(issues),
        any("Workbook_Received" in i for i in issues) and any("duplicate grain" in i for i in issues))
    er = {h: "" for h in REG.EVIDENCE_COLUMNS}
    er.update(Evidence_ID="EV-1", Consultant_ID="TST-01", Reporting_Year="2026", Week_No="40", Verification_Status="Verified",
              Record_Type="Consultant entry")
    issues = REG.check_evidence(REG.EVIDENCE_COLUMNS, [[er[h] for h in REG.EVIDENCE_COLUMNS]])
    rec("N14", "Evidence marked verified without a P&TS verifier", "issue reported", "; ".join(issues), any("verified" in i for i in issues))
    pdir = _copy_root(p("w40_issue", "05_Validation_and_Reconciliation"), p("neg_N15_portability"))
    bs = chr(92)                                    # built at run time: the source code itself holds no machine path
    textio.write_text(os.path.join(pdir, "planted.txt"), "data root: C:" + bs + bs.join(["Users", "someone", "PDC", "Data"]) + "\n")
    hits = pipeline.portability_scan(pdir)
    rec("N15", "Machine-specific path in an output", "portability scan reports it", f"{len(hits)} hit(s) in: {sorted({h.split(chr(58))[0] for h in hits})}", any("planted.txt" in h for h in hits))

    # S08/S09 - LibreOffice recalculation (independent formula engine)
    if libreoffice:
        sets = []
        for folder in ("w39", "w40_issue", "w40r_issue"):
            sets += sorted(os.path.join(p(folder, "01_Consultant_Workbooks"), f) for f in os.listdir(p(folder, "01_Consultant_Workbooks")))
        sets += filled + filled_r
        lo = recalc.run(sets, p("libreoffice"))
        rec("S08", "Stored values = values recalculated by LibreOffice", "every formula cell of every workbook equal after a forced recalculation",
            f"{lo.get('engine', '')}: {len(sets)} workbook(s), {lo.get('formula_cells', 0)} formula cell(s), {lo.get('differences', 0)} difference(s); "
            f"status {lo['status']}", lo["status"] == "PASS")
        planted = p("planted_TST-01.xlsx")
        col = L.K["Achievement_Pct"]
        wbv = openpyxl.load_workbook(good["TST-01"], data_only=True)
        rown = next(r for r in range(L.FIRST_ROW, L.FIRST_ROW + 40)
                    if isinstance(wbv["KPI_Input"][f"{col}{r}"].value, (int, float)) and not isinstance(wbv["KPI_Input"][f"{col}{r}"].value, bool))
        true_value = wbv["KPI_Input"][f"{col}{rown}"].value
        _patch(good["TST-01"], planted, _sheet_part(good["TST-01"], "KPI_Input"), _plant(f"{col}{rown}", "12345"))
        conv, _v = recalc.convert([planted], p("libreoffice_planted"))
        got = openpyxl.load_workbook(conv[planted], data_only=True)["KPI_Input"][f"{col}{rown}"].value if conv and conv.get(planted) else None
        rec("S09", "LibreOffice really recalculates (planted wrong stored value)",
            f"KPI_Input!{col}{rown}: stored 12345 is replaced by the true result {true_value}", f"after recalculation: {got}",
            got is not None and abs(float(got) - float(true_value)) < 1e-9)
        lo_detail = lo
    else:
        rec("S08", "Stored values = values recalculated by LibreOffice", "LibreOffice check", "LibreOffice disabled or not installed", "NOT TESTED")
        rec("S09", "LibreOffice really recalculates (planted wrong stored value)", "LibreOffice check", "LibreOffice disabled or not installed",
            "NOT TESTED")
        lo_detail = {"status": "NOT TESTED"}

    T.sort(key=lambda t: (t["id"][0] != "S", t["id"]))
    env = {"generator_version": VERSION, "python": platform.python_version(), "openpyxl": openpyxl.__version__,
           "xlsxwriter": xlsxwriter.__version__, "libreoffice": lo_detail.get("engine", "not used")}
    statuses = {t["status"] for t in T}
    result = {"result": "FAIL" if "FAIL" in statuses else ("PASS" if statuses == {"PASS"} else "PASS WITH NOT TESTED"), "tests": T, "environment": env,
              "fixture": fx, "libreoffice": lo_detail}
    textio.write_json(os.path.join(out, "selftest_results.json"), result)
    textio.write_text(os.path.join(out, "SELFTEST_REPORT.md"), report_md(result))
    return result


def report_md(res):
    s = [t for t in res["tests"] if t["id"].startswith("S")]
    n = [t for t in res["tests"] if t["id"].startswith("N")]
    env = res["environment"]
    return "\n".join([
        "# Self-test report - PDC consultant reporting generator", "",
        "> **TEST FIXTURE** - synthetic consultants TST-01..04, contracts TEST-C-001..008, KPIs TK01..08, weeks 2026-W37..W40. "
        "These tests prove the generator's mechanisms; they are not results on PDC data and do not replace the W39 reconciliation "
        "on the real sources.", "",
        f"Overall: **{res['result']}** - {sum(t['status'] == 'PASS' for t in res['tests'])} of {len(res['tests'])} tests pass.", "",
        f"Environment: Python {env['python']}, openpyxl {env['openpyxl']}, XlsxWriter {env['xlsxwriter']}, {env['libreoffice']}, "
        f"generator {env['generator_version']}.", "",
        "## Scenarios (the mechanism works)", "",
        md_table(["ID", "Test", "Expectation", "Observed", "Status"], [[t["id"], t["test"], t["expectation"], t["observed"], t["status"]] for t in s]),
        "", "## Negative controls (each safeguard catches its fault; PASS = fault detected)", "",
        md_table(["ID", "Fault injected", "Expected detection", "Observed", "Status"], [[t["id"], t["test"], t["expectation"], t["observed"], t["status"]] for t in n]),
        "", "Note: S08 compares stored values with LibreOffice's recalculation. Microsoft Excel itself was not available in this "
            "environment; Excel recalculates every workbook on open (fullCalcOnLoad), so Excel's own results are not affected by the "
            "stored values. Excel-specific behaviour is therefore listed as NOT TESTED in the acceptance gates."])
