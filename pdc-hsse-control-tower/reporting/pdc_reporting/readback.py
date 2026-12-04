"""Read a consultant workbook back (generated or returned by a consultant) and prove it is intact.

Checks per workbook:
  * structure      - required sheets, tables and workbook names exist; Data_Export header = ingestion contract;
  * formulas       - every calculated cell still holds the generator's formula (no overwritten / hard-coded values);
  * cached values  - the values Excel stored equal an independent re-computation from the input cells (stale or
                     non-recalculated files are rejected - openpyxl does not calculate formulas);
  * export rows    - returned as CSV text exactly as they will be written to Data_Export.csv.
"""
import datetime as dt
import re

import openpyxl

from . import excelcalc as xc, layout as L, workbook as WB

REQUIRED_NAMES = ["Reporting_Week_Key", "Week_Label", "Reporting_Year", "Week_No", "Consultant_ID", "Consultant_Name",
                  "Export_Consultant_Name", "Workbook_File", "Issued_Week_Key", "Data_Provenance_Flag", "KPI_Codes",
                  "Portfolio_Contracts", "Evidence_IDs", "Calendar_Keys"]


def _norm_formula(f):
    if f is None:
        return None
    s = str(f)
    s = s[1:] if s.startswith("=") else s
    s = s.replace("_xlfn.", "").replace("$", "").replace(" ", "")
    return s.upper()


def _v(x):
    """openpyxl cached value -> canonical python value ('' for blank)."""
    if x is None:
        return ""
    if isinstance(x, dt.datetime) and x.hour == 0 and x.minute == 0 and x.second == 0:
        return x
    return x


def csv_text(v):
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return xc.num_text(v)
    if isinstance(v, dt.datetime):
        return v.date().isoformat() if (v.hour, v.minute, v.second) == (0, 0, 0) else v.isoformat(sep=" ")
    return str(v)


def _table_rows(ws, first_row, ncols, nrows):
    out = []
    for r in ws.iter_rows(min_row=first_row, max_row=first_row + nrows - 1, max_col=ncols, values_only=True):
        out.append(list(r))
    return out


def _equal(a, b, tol=0.0):
    a = "" if a is None else a
    b = "" if b is None else b
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if xc.is_num(a) and xc.is_num(b):
        return abs(float(a) - float(b)) <= tol
    if isinstance(a, dt.datetime) or isinstance(b, dt.datetime):
        sa = a if not isinstance(a, dt.datetime) else xc.excel_date_serial(a)
        sb = b if not isinstance(b, dt.datetime) else xc.excel_date_serial(b)
        return xc.is_num(sa) and xc.is_num(sb) and abs(float(sa) - float(sb)) < 1e-6
    return str(a) == str(b)


def read(path, contract):
    rep = {"file": path.split("/")[-1], "status": "OK", "errors": [], "warnings": [], "checks": {}}

    def fail(check, msg):
        rep["errors"].append(f"{check}: {msg}")
        rep["checks"][check] = "FAIL"

    try:
        wbf = openpyxl.load_workbook(path, data_only=False)
        wbv = openpyxl.load_workbook(path, data_only=True)
    except Exception as e:  # not a workbook
        rep.update(status="FAIL", errors=[f"unreadable: {type(e).__name__}: {e}"])
        return rep, None

    # ---------------------------------------------------------------- structure
    missing_sheets = [s for s in L.SHEETS if s not in wbf.sheetnames]
    if missing_sheets:
        fail("required_worksheets", "missing " + ", ".join(missing_sheets))
        rep["status"] = "FAIL"
        return rep, None
    rep["checks"]["required_worksheets"] = "PASS"
    tables = {}
    for s in wbf.sheetnames:
        for tname, ref in wbf[s].tables.items():          # openpyxl: (table name, ref string)
            tables[tname] = (s, ref)
    missing_tables = [t for t in L.TABLES.values() if t not in tables]
    if missing_tables:
        fail("required_tables", "missing " + ", ".join(missing_tables))
    else:
        rep["checks"]["required_tables"] = "PASS"
    names = set(wbf.defined_names.keys())
    missing_names = [n for n in REQUIRED_NAMES if n not in names]
    if missing_names:
        fail("required_names", "missing " + ", ".join(missing_names))
    else:
        rep["checks"]["required_names"] = "PASS"

    ctl = {}
    for k, v in wbv["_Control"].iter_rows(min_row=2, max_col=2, values_only=True):
        if k:
            ctl[str(k)] = v
    rep["control"] = {k: ctl.get(k) for k in ("Schema_Version", "Generator_Version", "Consultant_ID", "Consultant_Name", "Workbook_File",
                                              "Issued_Week_Key", "Export_Name_Mode", "Rows", "Projects", "Template", "Test_Fixture")}
    if ctl.get("Template") == "Yes":
        rep["status"] = "TEMPLATE"
        return rep, None
    n_rows, n_projects = int(ctl.get("Rows") or 0), int(ctl.get("Projects") or 0)
    n_ev, n_kpis, n_weeks = int(ctl.get("Evidence_Slots") or 0), int(ctl.get("KPIs") or 0), int(ctl.get("Calendar_Weeks") or 0)

    # ---------------------------------------------------------------- export header
    wsx_v, wsx_f = wbv["Data_Export"], wbf["Data_Export"]
    header = [c.value for c in next(wsx_f.iter_rows(min_row=1, max_row=1))]
    header = [h for h in header if h is not None]
    expected = [c["name"] for c in contract["data_export"]["columns"]]
    additive = [c["name"] for c in contract["data_export"]["additive_columns"]]
    if header[:len(expected)] != expected or any(h not in additive for h in header[len(expected):]):
        fail("export_schema", f"Data_Export header differs from the ingestion contract: {header}")
    else:
        rep["checks"]["export_schema"] = "PASS"
    method = xc.Method(status_basis=ctl.get("Status_Basis") or "ratio", blank_rag=ctl.get("Blank_RAG_Label") or "",
                       record_key_template=ctl.get("Record_Key_Template") or None)
    lay = L.Layout(n_projects, n_rows, n_ev, n_kpis, n_weeks, header)

    # ---------------------------------------------------------------- formulas preserved
    bad = []
    total = 0

    def check_formulas(ws, patterns, cols, first, n, rowmap=lambda r: {"r": r}):
        nonlocal total
        idx = {name: i for i, (name, *_x) in enumerate(cols)} if cols and isinstance(cols[0], tuple) else {name: i for i, name in enumerate(cols)}
        for cname, pat in patterns.items():
            ci = idx[cname] + 1
            for r in range(first, first + n):
                total += 1
                got = ws.cell(row=r, column=ci).value
                want = "=" + pat.format(**rowmap(r))
                if _norm_formula(got) != _norm_formula(want):
                    bad.append(f"{ws.title}!{openpyxl.utils.get_column_letter(ci)}{r}")

    check_formulas(wbf["KPI_Input"], lay.kpi_input_formulas(method), L.KPI_INPUT, L.FIRST_ROW, n_rows)
    check_formulas(wbf["Portfolio"], lay.portfolio_formulas(), L.PORTFOLIO, L.FIRST_ROW, n_projects)
    check_formulas(wbf["Evidence_Register"], lay.evidence_formulas(), L.EVIDENCE, L.FIRST_ROW, n_ev)
    check_formulas(wsx_f, lay.export_formulas(method, WB.FALLBACK_KEY_TEMPLATE), header, L.EXPORT_FIRST_ROW, n_rows,
                   rowmap=lambda r: {"k": r + (L.FIRST_ROW - L.EXPORT_FIRST_ROW)})
    rep["formula_cells_checked"] = total
    rep["formula_cells_changed"] = len(bad)
    if bad:
        fail("formula_preservation", f"{len(bad)} calculated cell(s) no longer hold the generator formula, e.g. {', '.join(bad[:8])}")
    else:
        rep["checks"]["formula_preservation"] = "PASS"

    # ---------------------------------------------------------------- data validation rules present
    dv_ranges = " ".join(str(d.sqref) for d in wbf["KPI_Input"].data_validations.dataValidation)
    need = [L.K["Actual_Value"], L.K["Evidence_Reference"], L.K["Due_Date"], L.K["Closure_Status"]]
    missing_dv = [c for c in need if not re.search(rf"\b{c}{L.FIRST_ROW}\b", dv_ranges)]
    if n_rows and missing_dv:
        fail("validation_rules", "data validation missing on KPI_Input column(s) " + ", ".join(missing_dv))
    else:
        rep["checks"]["validation_rules"] = "PASS"

    # ---------------------------------------------------------------- rebuild the spec from the workbook inputs
    kv = wbv["KPI_Input"]
    kcols = [c[0] for c in L.KPI_INPUT]
    krows = _table_rows(kv, L.FIRST_ROW, len(kcols), n_rows)
    rows = []
    for vals in krows:
        d = dict(zip(kcols, vals))
        loaded = None
        if d["Loaded_From_Source"] == "Y":
            loaded = {"KPI_Value": d["Loaded_KPI_Value"], "Target": d["Loaded_Target"], "Achievement_Pct": d["Loaded_Achievement_Pct"],
                      "Status_Key": d["Loaded_Status_Key"], "RAG_Status": d["Loaded_RAG_Status"], "Record_Key": d["Loaded_Record_Key"],
                      "Source_File": d["Loaded_Source_File"], "Week_Label": d["Loaded_Week_Label"]}
        due = d["Due_Date"]
        rows.append({k: d[k] for k in ("Row_ID", "Contract_No", "KPI_Code", "KPI_Name", "Target_Value", "Unit_Proposed", "Direction",
                                       "Input_Route", "Applicability", "Evidence_Required", "Evidence_Reference", "Deficiency",
                                       "Corrective_Action", "Action_Owner", "Closure_Status", "Remarks", "KPI_Domain", "KPI_Definition",
                                       "Source_ID", "Performance_Profile", "Demo_Flag")}
                    | {"Actual_Value": d["Actual_Value"], "Due_Date": due, "loaded": loaded})
    pcols = [c[0] for c in L.PORTFOLIO]
    projects = [dict(zip(pcols, v)) for v in _table_rows(wbv["Portfolio"], L.FIRST_ROW, len(pcols), n_projects)]
    ecols = [c[0] for c in L.EVIDENCE]
    evidence = [dict(zip(ecols, v)) for v in _table_rows(wbv["Evidence_Register"], L.FIRST_ROW, len(ecols), n_ev)]
    evidence_used = [e for e in evidence if not xc.is_blank(e.get("Evidence_ID"))]
    kpi_codes = [{"KPI_Code": v[0]} for v in _table_rows(wbv["KPI_Reference"], L.FIRST_ROW, 1, n_kpis) if v[0] is not None]
    cal = []
    for v in wbv["_Lists"].iter_rows(min_row=2, max_row=1 + n_weeks, max_col=len(L.CALENDAR), values_only=True):
        if v[0] is None:
            continue
        cal.append({"Week_Key": v[0], "Week_Label": v[1], "Week_Start": v[2], "Week_End": v[3], "Submission_Deadline": v[4]})
    wk_key = wbv["Overview"]["C13"].value
    spec = {"rows": rows, "projects": projects, "evidence": evidence, "kpi_ref": kpi_codes, "calendar": cal,
            "week": {"Week_Key": wk_key}, "issued_week_key": ctl.get("Issued_Week_Key"), "method": method,
            "consultant": {"Consultant_ID": ctl.get("Consultant_ID")}, "workbook_file": ctl.get("Workbook_File"),
            "provenance_flag": ctl.get("Data_Provenance_Flag") or "", "export_columns": header,
            "export_consultant_name": ctl.get("Export_Consultant_Name") or ""}
    mirror = WB.compute(spec)

    # ---------------------------------------------------------------- cached values vs re-computation
    xrows = _table_rows(wsx_v, L.EXPORT_FIRST_ROW, len(header), n_rows)
    diffs = []
    for i, (vals, exp) in enumerate(zip(xrows, mirror["export"])):
        for j, c in enumerate(header):
            if not _equal(_v(vals[j]), exp[c]):
                diffs.append((i + L.EXPORT_FIRST_ROW, c, vals[j], exp[c]))
    vstat = [r[4] for r in _table_rows(wbv["Validation"], L.FIRST_ROW, 6, len(WB.VALIDATION_CHECKS))]
    vdiff = [(WB.VALIDATION_CHECKS[i][0], got, exp["Status"]) for i, (got, exp) in enumerate(zip(vstat, mirror["validation"])) if got != exp["Status"]]
    rep["cached_value_differences"] = len(diffs)
    if diffs or vdiff:
        sample = "; ".join(f"Data_Export row {r} {c}: stored {a!r} expected {b!r}" for r, c, a, b in diffs[:5])
        if vdiff:
            sample += "; validation " + ", ".join(f"{a}: stored {b} expected {c}" for a, b, c in vdiff[:5])
        fail("cached_values", f"{len(diffs)} export cell(s) / {len(vdiff)} validation status(es) differ from a re-computation of the inputs "
                              f"(open the workbook in Excel, let it recalculate, save) - {sample}")
    else:
        rep["checks"]["cached_values"] = "PASS"

    rep["validation"] = {WB.VALIDATION_CHECKS[i][0]: {"count": mirror["validation"][i]["Result_Count"], "status": mirror["validation"][i]["Status"]}
                         for i in range(len(WB.VALIDATION_CHECKS))}
    rep["overview"] = mirror["overview"]
    rep["portfolio"] = [{**{k: p.get(k) for k in ("Contract_No", "Project_Name", "Project_Short_Name", "Operation_Area_Code", "Department_Code",
                                                  "Contractor_ID", "Contractor", "Consultant_ID")}, **m}
                        for p, m in zip(projects, mirror["projects"])]
    rep["evidence"] = [{**{k: e.get(k) for k in ecols}, **m} for e, m in zip(evidence, mirror["evidence"]) if not xc.is_blank(e.get("Evidence_ID"))]
    rep["evidence_count"] = len(evidence_used)
    export_rows = [{c: csv_text(_v(vals[j])) for j, c in enumerate(header)} for vals in xrows]
    rep["export_rows"] = len(export_rows)
    rep["status"] = "FAIL" if rep["errors"] else "OK"
    return rep, {"header": header, "rows": export_rows, "control": ctl, "inputs": rows}
