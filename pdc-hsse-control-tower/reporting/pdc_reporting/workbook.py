"""Consultant reporting workbook: value mirror (compute) and XlsxWriter output (write).

compute(spec) evaluates, in Python, every formula that write(spec) puts into the workbook, in the same order
and with Excel's comparison semantics, so each formula cell carries a correct cached value.
"""
import datetime as dt

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name

from . import SCHEMA_VERSION, VERSION, excelcalc as xc, layout as L

NAVY, INK, MUTED, PROV = "#0B3A5B", "#344054", "#667085", "#B54708"
GREEN, AMBER, RED, GREY = "#12B76A", "#F79009", "#D92D20", "#98A2B3"
FILL_INPUT, FILL_CALC, FILL_REF, FILL_HEAD = "#FFF6D9", "#F2F4F7", "#FFFFFF", NAVY
FONT = "Segoe UI"
NO_CUTOFF = "Not Defined — Submission Cut-off Pending"
FALLBACK_KEY_TEMPLATE = "{C}|{P}|{K}|{Y}|{W2}"
PENDING_ROUTE_LABEL = "Pending classification"

VALIDATION_CHECKS = [
    # id, check, scope, type (FAIL/INFO/PENDING), guidance
    ("V01", "Missing required inputs (consultant-entered KPIs without a value)", "KPI_Input", "FAIL",
     "Filter KPI_Input > Input_Status = 'Missing - required' and enter the actual values. Leave blank only if the value truly does not exist and explain in Remarks."),
    ("V02", "Invalid data types (value not a number, due date not a date)", "KPI_Input", "FAIL",
     "Replace text in Actual_Value with a number; enter Due_Date as a date."),
    ("V03", "Duplicate KPI records (same contract and KPI twice)", "KPI_Input", "FAIL",
     "Contact P&TS - the workbook must be re-issued; do not delete rows."),
    ("V04", "Unknown KPI codes (not in the KPI master)", "KPI_Input", "FAIL", "Contact P&TS - KPI master and workbook differ."),
    ("V05", "Unknown contract numbers (not in this portfolio)", "KPI_Input", "FAIL", "Contact P&TS - portfolio and KPI rows differ."),
    ("V06", "Incorrect consultant assignment (project assigned to another consultant)", "Portfolio", "FAIL",
     "Contact P&TS - the frozen project master assigns this contract to another consultant."),
    ("V07", "Invalid reporting week (not in the submission calendar, or not the issued week)", "Overview", "FAIL",
     "The reporting week is set by P&TS; do not change it. Ask P&TS to re-issue the workbook if the week is wrong."),
    ("V08", "Missing required evidence references", "KPI_Input", "FAIL",
     "Register the evidence in Evidence_Register, then select its Evidence_ID in KPI_Input > Evidence_Reference."),
    ("V09", "Invalid applicability (value entered for a KPI that is not applicable)", "KPI_Input", "FAIL",
     "Clear the value or ask P&TS to review the KPI applicability."),
    ("V10", "Formula errors in calculated cells", "All sheets", "FAIL", "Do not edit calculated cells. Contact P&TS if the error persists."),
    ("V11", "Export completeness (blank technical keys in Data_Export)", "Data_Export", "FAIL", "Contact P&TS - export keys must never be blank."),
    ("V12", "Duplicate export records (Record_Key)", "Data_Export", "FAIL", "Contact P&TS - the export must have one row per record."),
    ("V13", "Evidence register entries with issues", "Evidence_Register", "FAIL", "See Evidence_Register > Entry_Check for each row."),
    ("V14", "KPI rows referencing an evidence ID that is not registered", "KPI_Input", "FAIL",
     "Register the evidence item or correct the Evidence_Reference."),
    ("V15", "Values changed since the workbook was issued (information)", "KPI_Input", "INFO",
     "Information only: changed values are recalculated and exported."),
    ("V16", "KPI rows whose input route is pending P&TS classification", "KPI_Input", "PENDING",
     "No action for the consultant: P&TS must approve the KPI input routing before completeness can be assessed."),
    ("V17", "Record_Key template not verified against history (information)", "Data_Export", "INFO",
     "Information only: keys of new records use the documented fallback template."),
]


# ============================================================================================ mirror
def _text(v):
    return "" if v is None else v


def compute(spec):
    """Return a dict of computed values keyed by sheet; mirrors the formulas of layout.Layout exactly."""
    method = spec["method"]
    rows, projects, evidence = spec["rows"], spec["projects"], spec["evidence"]
    week = spec.get("week") or {}
    cal_keys = [w["Week_Key"] for w in spec["calendar"]]
    wk = week.get("Week_Key")
    cal = {w["Week_Key"]: w for w in spec["calendar"]}
    if wk in (None, ""):
        w_label = ""
    elif wk in cal:
        w_label = cal[wk]["Week_Label"] if isinstance(cal[wk]["Week_Label"], str) else ""
    else:
        w_label = "Week not in calendar"
    year = int(wk // 100) if wk else ""
    weekno = int(wk % 100) if wk else ""
    kpi_codes = [k["KPI_Code"] for k in spec["kpi_ref"]]
    contracts = [p["Contract_No"] for p in projects]
    ev_ids = [e.get("Evidence_ID") for e in evidence if not xc.is_blank(e.get("Evidence_ID"))]
    portfolio_by = {}
    for p in projects:
        portfolio_by.setdefault(str(p["Contract_No"]).casefold(), p)

    def plook(contract, col):
        p = portfolio_by.get(str(contract).casefold())
        if p is None:
            return None
        v = p.get(col)
        return v if isinstance(v, str) else ""        # T(INDEX(...)): text or ""

    out_rows = []
    row_ids = [r["Row_ID"] for r in rows]
    for r in rows:
        v, t = r.get("Actual_Value"), r.get("Target_Value")
        ld = r.get("loaded")
        loaded_flag = "Y" if ld is not None else "N"
        changed = (not (xc.same(v, ld.get("KPI_Value")) and xc.same(t, ld.get("Target")))) if ld is not None else True
        carry = loaded_flag == "Y" and changed is False
        ratio = xc.achievement_ratio(v, t, r.get("Direction"))
        ratio_cell = "" if ratio is None else ratio
        if carry:
            ach = "" if xc.is_blank(ld.get("Achievement_Pct")) else ld.get("Achievement_Pct")
        else:
            ach = "" if ratio is None else xc.excel_round(ratio * 100, 2)
        if carry:
            sk = "" if xc.is_blank(ld.get("Status_Key")) else ld.get("Status_Key")
        elif method.status_basis == "pct":
            sk = "" if ach == "" else (1 if ach >= 100 else 2 if ach >= 90 else 3)
        else:
            sk = "" if ratio is None else (1 if ratio >= 1 else 2 if ratio >= 0.9 else 3)
        if carry:
            rag = "" if xc.is_blank(ld.get("RAG_Status")) else ld.get("RAG_Status")
        else:
            rag = method.blank_rag if sk == "" else xc.RAG_LABELS[sk]
        route = r.get("Input_Route") or PENDING_ROUTE_LABEL
        if xc.is_blank(v):
            inp = next((st for lab, st in L.ROUTE_LABELS_BLANK_STATE if lab.casefold() == str(route).casefold()), "Not entered (route pending)")
        else:
            inp = "Entered" if xc.is_num(v) else "Invalid value"
        ref = r.get("Evidence_Reference")
        if not xc.is_blank(ref):
            evs = "Referenced" if any(xc.xeq(e, ref) for e in ev_ids) else "Reference not in register"
        else:
            req = str(r.get("Evidence_Required") or "")
            evs = "Required - missing" if req.upper() == "Y" else "Not required" if req.upper() == "N" else "Requirement pending"
        dup = sum(1 for x in row_ids if xc.xeq(x, r["Row_ID"]))
        kpi_known = any(xc.xeq(k, r["KPI_Code"]) for k in kpi_codes)
        contract_known = any(xc.xeq(c, r["Contract_No"]) for c in contracts)
        due = r.get("Due_Date")
        app = str(r.get("Applicability") or "")
        msgs = ""
        msgs += "Missing value; " if inp == "Missing - required" else ""
        msgs += "Not a number; " if inp == "Invalid value" else ""
        msgs += "Due date not a date; " if (not xc.is_blank(due) and not isinstance(due, (dt.date, dt.datetime)) and not xc.is_num(due)) else ""
        msgs += "Evidence missing; " if evs == "Required - missing" else ""
        msgs += "Unknown evidence ID; " if evs == "Reference not in register" else ""
        msgs += "Duplicate row; " if dup > 1 else ""
        msgs += "Unknown KPI; " if not kpi_known else ""
        msgs += "Unknown contract; " if not contract_known else ""
        msgs += "Value on non-applicable KPI; " if (app[:14].casefold() == "not applicable" and inp == "Entered") else ""
        project = plook(r["Contract_No"], "Project_Short_Name")
        out_rows.append({
            "Project": "Unknown contract" if project is None else project,
            "Achievement_Pct": ach, "RAG_Status": rag, "Input_Status": inp, "Evidence_Status": evs,
            "Row_Validation": "OK" if msgs == "" else msgs[:-2], "Reporting_Week": w_label,
            "Value_Changed": changed, "Achievement_Ratio": ratio_cell, "Status_Key": sk, "Dup_Count": dup,
            "KPI_Known": kpi_known, "Contract_Known": contract_known, "Loaded_From_Source": loaded_flag,
        })

    # ---- portfolio
    out_projects = []
    for p in projects:
        mine = [(r, o) for r, o in zip(rows, out_rows) if xc.xeq(r["Contract_No"], p["Contract_No"])]
        req = sum(1 for r, o in mine if str(r.get("Input_Route") or "").casefold() == "consultant-entered")
        comp = sum(1 for r, o in mine if str(r.get("Input_Route") or "").casefold() == "consultant-entered" and o["Input_Status"] == "Entered")
        ent = sum(1 for r, o in mine if o["Input_Status"] == "Entered")
        evr = sum(1 for r, o in mine if str(r.get("Evidence_Required") or "").upper() == "Y")
        evf = sum(1 for r, o in mine if str(r.get("Evidence_Required") or "").upper() == "Y" and o["Evidence_Status"] == "Referenced")
        evp = sum(1 for r, o in mine if str(r.get("Evidence_Required") or "").casefold() == "pending")
        if evr == 0:
            ev_status = "Requirement pending" if evp > 0 else "No evidence required"
        else:
            ev_status = "Complete" if evf >= evr else f"{evf} of {evr} referenced"
        issues = sum(1 for r, o in mine if o["Row_Validation"] != "OK")
        out_projects.append({
            "Reporting_Week": w_label, "KPI_Rows": len(mine), "Required_Inputs": req, "Completed_Inputs": comp,
            "Input_Completion": "" if req == 0 else comp / req, "Values_Entered": ent, "Evidence_Required": evr,
            "Evidence_Referenced": evf, "Evidence_Status": ev_status, "Validation_Issues": issues,
            "Validation_Status": "Draft / Incomplete" if issues > 0 else ("Routing pending" if req == 0 else "Ready"),
        })

    # ---- evidence
    out_evidence = []
    for e in evidence:
        eid = e.get("Evidence_ID")
        if xc.is_blank(eid):
            out_evidence.append({"Reporting_Week": "", "Verification_Status": "", "Record_Type": "", "Entry_Check": ""})
            continue
        m = ""
        m += "Duplicate ID; " if sum(1 for x in ev_ids if xc.xeq(x, eid)) > 1 else ""
        m += "Unknown contract; " if not any(xc.xeq(c, e.get("Contract_No")) for c in contracts) else ""
        m += "Unknown KPI; " if not any(xc.xeq(k, e.get("KPI_Code")) for k in kpi_codes) else ""
        m += "Reference missing; " if xc.is_blank(e.get("Evidence_Reference")) else ""
        d = e.get("Evidence_Date")
        m += "Date not a date; " if (not xc.is_blank(d) and not isinstance(d, (dt.date, dt.datetime)) and not xc.is_num(d)) else ""
        out_evidence.append({"Reporting_Week": w_label, "Verification_Status": "Not verified - pending P&TS review",
                             "Record_Type": "SYNTHETIC - illustrative only" if e.get("Synthetic_Flag") == "Y" else "Consultant entry",
                             "Entry_Check": "OK" if m == "" else m[:-2]})

    # ---- data export
    tpl = method.record_key_template or FALLBACK_KEY_TEMPLATE
    cid = spec["consultant"]["Consultant_ID"] if spec.get("consultant") else ""
    out_export = []
    for r, o in zip(rows, out_rows):
        ld = r.get("loaded") or {}
        key = ld.get("Record_Key")
        if xc.is_blank(key):
            key = xc.key_from_template(tpl, cid, r["Contract_No"], r["KPI_Code"], year, weekno)
        due = r.get("Due_Date")
        if xc.is_blank(due):
            due_x = ""
        elif isinstance(due, (dt.date, dt.datetime)) or xc.is_num(due):
            due_x = xc.iso_date(due)
        else:
            due_x = due
        rec = {
            "Record_Key": key, "Consultant_ID": cid, "Consultant_Name": spec.get("export_consultant_name", ""),
            "Contract_No": r["Contract_No"],
            "Project_Name": _text(plook(r["Contract_No"], "Export_Project_Name")),
            "Contractor_Name": _text(plook(r["Contract_No"], "Export_Contractor_Name")),
            "Operating_Area": _text(plook(r["Contract_No"], "Operation_Area_Code")),
            "Department": _text(plook(r["Contract_No"], "Department_Code")),
            "Performance_Profile": "" if xc.is_blank(r.get("Performance_Profile")) else r.get("Performance_Profile"),
            "KPI_Code": r["KPI_Code"], "Source_ID": "" if xc.is_blank(r.get("Source_ID")) else r.get("Source_ID"),
            "KPI_Name": "" if xc.is_blank(r.get("KPI_Name")) else r.get("KPI_Name"),
            "Reporting_Year": year, "Week_No": weekno,
            "Week_Label": ld.get("Week_Label") if not xc.is_blank(ld.get("Week_Label")) else w_label,
            "KPI_Value": r.get("Actual_Value") if xc.is_num(r.get("Actual_Value")) else "",
            "Target": r.get("Target_Value") if xc.is_num(r.get("Target_Value")) else "",
            "Achievement_Pct": o["Achievement_Pct"], "Status_Key": o["Status_Key"], "RAG_Status": o["RAG_Status"],
            "Deficiency": _text(r.get("Deficiency")), "Corrective_Action": _text(r.get("Corrective_Action")),
            "Action_Owner": _text(r.get("Action_Owner")), "Due_Date": due_x, "Closure_Status": _text(r.get("Closure_Status")),
            "Source_File": spec["workbook_file"],
            "Demo_Flag": r.get("Demo_Flag") if not xc.is_blank(r.get("Demo_Flag")) else _text(spec.get("provenance_flag")),
            "Contractor_ID": _text(plook(r["Contract_No"], "Contractor_ID")),
        }
        out_export.append({c: rec[c] for c in spec["export_columns"]})

    # ---- validation
    statuses = [o["Input_Status"] for o in out_rows]
    counts = {
        "V01": statuses.count("Missing - required"),
        "V02": statuses.count("Invalid value") + sum(1 for r in rows if not xc.is_blank(r.get("Due_Date"))
                                                     and not isinstance(r.get("Due_Date"), (dt.date, dt.datetime)) and not xc.is_num(r.get("Due_Date"))),
        "V03": sum(1 for o in out_rows if o["Dup_Count"] > 1),
        "V04": sum(1 for o in out_rows if not o["KPI_Known"]),
        "V05": sum(1 for o in out_rows if not o["Contract_Known"]),
        "V06": sum(1 for p in projects if not xc.is_blank(p.get("Consultant_ID")) and not xc.xeq(p.get("Consultant_ID"), cid)),
        "V07": (0 if (wk in cal_keys) else 1) + (1 if (spec.get("issued_week_key") not in (None, "") and wk != spec.get("issued_week_key")) else 0),
        "V08": sum(1 for o in out_rows if o["Evidence_Status"] == "Required - missing"),
        "V09": sum(1 for r, o in zip(rows, out_rows) if str(r.get("Applicability") or "")[:14].casefold() == "not applicable" and o["Input_Status"] == "Entered"),
        "V10": 0,
        "V11": sum(int(xc.is_blank(x.get("Record_Key"))) + int(xc.is_blank(x.get("Consultant_ID"))) + int(xc.is_blank(x.get("Contract_No")))
                   + int(xc.is_blank(x.get("KPI_Code"))) for x, r in zip(out_export, rows) if not xc.is_blank(r.get("Row_ID"))),
        "V12": 0,
        "V13": sum(1 for e, o in zip(evidence, out_evidence) if not xc.is_blank(e.get("Evidence_ID")) and o["Entry_Check"] != "OK"),
        "V14": sum(1 for o in out_rows if o["Evidence_Status"] == "Reference not in register"),
        "V15": sum(1 for o in out_rows if o["Value_Changed"] is True and o["Loaded_From_Source"] == "Y"),
        "V16": sum(1 for r in rows if str(r.get("Input_Route") or "").casefold() == PENDING_ROUTE_LABEL.casefold()),
        "V17": 0 if method.record_key_template else 1,
    }
    keys = [str(x.get("Record_Key")).casefold() for x in out_export]
    counts["V12"] = sum(1 for k in keys if keys.count(k) > 1)
    out_validation = []
    for cid_, _check, _scope, typ, _g in VALIDATION_CHECKS:
        n = counts[cid_]
        status = "PASS" if n == 0 else {"FAIL": "FAIL", "INFO": "INFO", "PENDING": "PENDING"}[typ]
        out_validation.append({"Result_Count": n, "Status": status})

    # ---- overview
    assigned = len([c for c in contracts if not xc.is_blank(c)])
    kpi_rows = len([r for r in rows if not xc.is_blank(r["Row_ID"])])
    entered = statuses.count("Entered")
    required = sum(1 for r in rows if str(r.get("Input_Route") or "").casefold() == "consultant-entered")
    completed = sum(1 for r, o in zip(rows, out_rows) if str(r.get("Input_Route") or "").casefold() == "consultant-entered" and o["Input_Status"] == "Entered")
    ev_req = sum(1 for r in rows if str(r.get("Evidence_Required") or "").upper() == "Y")
    ev_ref = sum(1 for r, o in zip(rows, out_rows) if str(r.get("Evidence_Required") or "").upper() == "Y" and o["Evidence_Status"] == "Referenced")
    ev_pend = sum(1 for r in rows if str(r.get("Evidence_Required") or "").casefold() == "pending")
    failing = sum(1 for v in out_validation if v["Status"] == "FAIL")
    if failing > 0:
        readiness = "Draft / Incomplete - resolve the failing validation checks"
    elif required == 0:
        readiness = "Not assessable - input routing pending P&TS approval"
    else:
        readiness = "Ready for submission"
    deadline = cal[wk]["Submission_Deadline"] if wk in cal else None
    ov = {
        "Week_Label": w_label, "Reporting_Year": year, "Week_No": weekno,
        "Week_Start": cal[wk]["Week_Start"] if wk in cal else "", "Week_End": cal[wk]["Week_End"] if wk in cal else "",
        "Cutoff": deadline if deadline is not None else NO_CUTOFF,
        "Assigned": assigned, "KPI_Rows": kpi_rows, "Entered": entered, "Value_Completion": "" if kpi_rows == 0 else entered / kpi_rows,
        "Required": required, "Completed": completed,
        "Reporting_Completion": "Not available - input routing pending P&TS approval" if required == 0 else completed / required,
        "Ev_Required": ev_req, "Ev_Referenced": ev_ref,
        "Ev_Coverage": (("Not available - evidence requirement pending" if ev_pend > 0 else "No evidence required") if ev_req == 0 else ev_ref / ev_req),
        "Failing": failing, "Readiness": readiness,
    }
    ov["Summary"] = (f"This workbook covers {assigned} assigned project(s) and {kpi_rows} KPI row(s) for {w_label}. "
                     f"{entered} KPI value(s) are entered; {failing} validation check(s) fail. Status: {readiness}.")
    return {"rows": out_rows, "projects": out_projects, "evidence": out_evidence, "export": out_export,
            "validation": out_validation, "validation_counts": counts, "overview": ov}


# ============================================================================================ writer
class Styles:
    def __init__(self, wb):
        def f(**kw):
            base = {"font_name": FONT, "font_size": 10, "font_color": INK, "valign": "vcenter"}
            base.update(kw)
            return wb.add_format(base)
        b = {"border": 1, "border_color": "#D0D5DD"}
        self.title = f(bold=True, font_size=16, font_color="#FFFFFF", bg_color=NAVY)
        self.title_fill = f(bg_color=NAVY)
        self.subtitle = f(font_size=10, font_color=MUTED)
        self.banner = f(bold=True, font_color=PROV, bg_color="#FEF0C7", text_wrap=True, border=1, border_color="#FEC84B")
        self.banner_test = f(bold=True, font_color="#FFFFFF", bg_color=RED, text_wrap=True)
        self.section = f(bold=True, font_size=11, font_color=NAVY, bottom=2, bottom_color=GREEN)
        self.label = f(font_color=MUTED, text_wrap=True, **b)
        self.value = f(bold=True, text_wrap=True, **b)
        self.value_param = f(bold=True, font_size=12, font_color=NAVY, bg_color="#E8F1F8", border=2, border_color=NAVY)
        self.value_param_edit = f(bold=True, font_size=12, font_color=NAVY, bg_color=FILL_INPUT, border=2, border_color=NAVY, locked=False)
        self.value_pct = f(bold=True, num_format="0.0%", align="left", **b)
        self.value_int = f(bold=True, num_format="#,##0", align="left", **b)
        self.value_plain = f(bold=True, num_format="0", align="left", **b)
        self.value_date = f(bold=True, num_format="yyyy-mm-dd", align="left", **b)
        self.value_dt = f(bold=True, num_format="yyyy-mm-dd hh:mm", align="left", **b)
        self.note = f(font_color=MUTED, italic=True, text_wrap=True, valign="top")
        self.body = f(text_wrap=True, valign="top")
        self.body_ar = f(text_wrap=True, valign="top", reading_order=2, align="right")
        self.head = f(bold=True, font_color="#FFFFFF", bg_color=FILL_HEAD, text_wrap=True, border=1, border_color="#FFFFFF")
        self.head_ar = f(bold=True, font_color="#FFFFFF", bg_color=FILL_HEAD, text_wrap=True, reading_order=2, align="right")
        self.legend_in = f(font_size=9, bg_color=FILL_INPUT, border=1, border_color="#E9D7A5")
        self.legend_calc = f(font_size=9, bg_color=FILL_CALC, border=1, border_color="#D0D5DD")
        self.legend_ref = f(font_size=9, bg_color=FILL_REF, border=1, border_color="#D0D5DD")
        # table cells
        self.ref = f(**b)
        self.ref_wrap = f(text_wrap=True, **b)
        self.ref_num = f(num_format="General", **b)
        self.ref_int = f(num_format="0", **b)
        self.key = f(bold=True, **b)
        self.inp = f(bg_color=FILL_INPUT, locked=False, **b)
        self.inp_num = f(bg_color=FILL_INPUT, locked=False, num_format="General", **b)
        self.inp_date = f(bg_color=FILL_INPUT, locked=False, num_format="yyyy-mm-dd", **b)
        self.inp_wrap = f(bg_color=FILL_INPUT, locked=False, text_wrap=True, **b)
        self.calc = f(bg_color=FILL_CALC, **b)
        self.calc_wrap = f(bg_color=FILL_CALC, text_wrap=True, **b)
        self.calc_num2 = f(bg_color=FILL_CALC, num_format="0.00", **b)
        self.calc_pct = f(bg_color=FILL_CALC, num_format="0.0%", **b)
        self.calc_int = f(bg_color=FILL_CALC, num_format="#,##0", **b)
        self.calc_ratio = f(bg_color=FILL_CALC, num_format="0.000000", **b)
        self.audit = f(font_color=MUTED, **b)
        self.audit_num = f(font_color=MUTED, num_format="General", **b)
        self.machine = f(font_name="Calibri", font_size=10, font_color="#000000")
        self.machine_head = f(font_name="Calibri", font_size=10, bold=True, font_color="#000000", bg_color="#D9E2EC")
        self.date = f(num_format="yyyy-mm-dd", **b)
        self.datetime = f(num_format="yyyy-mm-dd hh:mm", **b)
        # conditional formats
        self.cf_green = wb.add_format({"bg_color": "#D1FADF", "font_color": "#027A48"})
        self.cf_amber = wb.add_format({"bg_color": "#FEF0C7", "font_color": "#B54708"})
        self.cf_red = wb.add_format({"bg_color": "#FEE4E2", "font_color": "#B42318"})
        self.cf_grey = wb.add_format({"bg_color": "#EAECF0", "font_color": "#344054", "bold": True})
        self.cf_issue = wb.add_format({"font_color": PROV, "bold": True})
        self.cf_ok = wb.add_format({"font_color": "#027A48"})


def _cell_fmt(st, kind, name):
    if kind == "input":
        if name in ("Actual_Value",):
            return st.inp_num
        if name in ("Due_Date", "Evidence_Date"):
            return st.inp_date
        if name in ("Deficiency", "Corrective_Action", "Remarks", "Evidence_Reference"):
            return st.inp_wrap
        return st.inp
    if kind == "calc":
        if name == "Achievement_Pct":
            return st.calc_num2
        if name in ("Input_Completion",):
            return st.calc_pct
        if name in ("KPI_Rows", "Required_Inputs", "Completed_Inputs", "Values_Entered", "Evidence_Required",
                    "Evidence_Referenced", "Validation_Issues", "Result_Count", "Dup_Count", "Status_Key"):
            return st.calc_int
        if name == "Achievement_Ratio":
            return st.calc_ratio
        if name in ("Row_Validation", "Entry_Check", "Evidence_Status"):
            return st.calc_wrap
        return st.calc
    if kind == "audit":
        return st.audit_num
    if kind == "key":
        return st.key
    if name in ("KPI_Definition", "Description", "Calculation_Method", "What_To_Do", "Check", "Project_Verification_Status",
                "Evidence_Requirement", "Route_Source", "RAG_Thresholds", "KPI_Name", "Project_Name"):
        return st.ref_wrap
    if name in ("Target_Value", "Target"):
        return st.ref_num
    return st.ref


def _write_value(ws, r, c, v, fmt):
    if v is None or v == "":
        ws.write_blank(r, c, None, fmt)
    elif isinstance(v, bool):
        ws.write_boolean(r, c, v, fmt)
    elif isinstance(v, (int, float)):
        ws.write_number(r, c, v, fmt)
    elif isinstance(v, dt.datetime):
        ws.write_datetime(r, c, v, fmt)
    elif isinstance(v, dt.date):
        ws.write_datetime(r, c, dt.datetime(v.year, v.month, v.day), fmt)
    else:
        ws.write_string(r, c, str(v), fmt)


def _formula(ws, r, c, formula, fmt, value):
    if isinstance(value, bool):
        ws.write_formula(r, c, "=" + formula, fmt, value)           # XlsxWriter stores a real boolean (t="b")
    elif value is None:
        ws.write_formula(r, c, "=" + formula, fmt, "")
    elif isinstance(value, (dt.date, dt.datetime)):
        ws.write_formula(r, c, "=" + formula, fmt, xc.excel_date_serial(value))
    else:
        ws.write_formula(r, c, "=" + formula, fmt, value)


def _title(ws, st, title, subtitle, width_cols, banner=None, banner_fmt=None, banner_span=(0, 0)):
    for c in range(width_cols):
        ws.write_blank(0, c, None, st.title_fill)
    ws.write_string(0, 0, title, st.title)
    ws.set_row(0, 30)
    ws.write_string(1, 0, subtitle, st.subtitle)
    ws.set_row(1, 18)
    if banner:
        if banner_span[1] > banner_span[0]:                 # layout block above the tables (never a machine table)
            ws.merge_range(2, banner_span[0], 2, banner_span[1], banner, banner_fmt or st.banner)
        else:
            ws.write_string(2, banner_span[0], banner, banner_fmt or st.banner)
        ws.set_row(2, 34)


def _legend(ws, st, row, col):
    ws.write_string(row, col, "Input (editable)", st.legend_in)
    ws.write_string(row, col + 1, "Calculated (locked)", st.legend_calc)
    ws.write_string(row, col + 2, "Reference (locked)", st.legend_ref)


def _print(ws, st, spec, header_row, landscape=True, paper=9, pages_wide=1, repeat_cols=None):
    """paper 9 = A4, 8 = A3; wide registers print on A3 over pages_wide pages with the key columns repeated."""
    if landscape:
        ws.set_landscape()
    ws.set_paper(paper)
    ws.fit_to_pages(pages_wide, 0)
    if repeat_cols is not None:
        ws.repeat_columns(repeat_cols[0], repeat_cols[1])
    ws.set_margins(left=0.4, right=0.4, top=0.6, bottom=0.6)
    if header_row is not None:
        ws.repeat_rows(header_row)
    who = spec["consultant"]["Consultant_ID"] if spec.get("consultant") else "TEMPLATE"
    wk = spec.get("week") or {}
    ws.set_footer(f'&L&8{who} · Week {wk.get("Week_Key", "-")}&C&8Page &P of &N&R&8PDC Consultant Reporting Workbook {SCHEMA_VERSION}')
    ws.hide_gridlines(2)


def _table(ws, name, cols, first_row_1based, n_rows, st):
    hr = first_row_1based - 2               # 0-based header row
    last = hr + max(n_rows, 1)
    ws.add_table(hr, 0, last, len(cols) - 1, {
        "name": name, "style": "Table Style Light 1", "banded_rows": False, "autofilter": True,
        "columns": [{"header": c[0], "header_format": st.head} for c in cols]})
    ws.set_row(hr, 30)
    for i, (cname, kind, width) in enumerate(cols):
        opts = {}
        if kind == "audit":
            opts = {"level": 1, "hidden": True}
        # header names contain no spaces (field names), so Excel cannot wrap them: give each column room for its name
        ws.set_column(i, i, max(width, min(len(cname) + 3, 32)), None, opts)


def write(spec, path):
    """Write one workbook. spec as assembled by model.py; returns the computed mirror."""
    calc = compute(spec)
    method = spec["method"]
    rows, projects, evidence = spec["rows"], spec["projects"], spec["evidence"]
    n_ev_slots = max(len(evidence), spec.get("evidence_slots", 0))
    evidence_full = list(evidence) + [{}] * (n_ev_slots - len(evidence))
    calc_ev = calc["evidence"] + [{"Reporting_Week": "", "Verification_Status": "", "Record_Type": "", "Entry_Check": ""}] * (n_ev_slots - len(evidence))
    lay = L.Layout(len(projects), len(rows), n_ev_slots, len(spec["kpi_ref"]), len(spec["calendar"]), spec["export_columns"])
    created = spec.get("created") or dt.datetime(2026, 1, 1)
    wb = xlsxwriter.Workbook(path, {"strings_to_numbers": False, "strings_to_formulas": False, "strings_to_urls": False})
    wb.set_properties({"title": f"PDC HSSE Consultant Reporting Workbook - {spec['title_suffix']}", "subject": "Weekly HSSE KPI reporting",
                       "author": "PDC Consultant Reporting Package " + VERSION, "company": "", "created": created,
                       "comments": "Generated deterministically; see _Control for the source fingerprints."})
    wb.set_calc_mode("auto")
    st = Styles(wb)
    ws = {name: wb.add_worksheet(name) for name in L.SHEETS}
    cons = spec.get("consultant") or {}
    week = spec.get("week") or {}
    template = spec.get("template", False)
    ov = calc["overview"]
    disclosure = spec.get("provenance_text") or ""
    banner_fmt = st.banner_test if spec.get("test_fixture") else st.banner
    who = f"{cons.get('Consultant_Name', 'Template')} ({cons.get('Consultant_ID', '-')})" if cons else "Master template - not assigned to a consultant"
    sub = f"{who} · Reporting week {week.get('Week_Key', '-')} · {SCHEMA_VERSION}"

    # ---------------------------------------------------------------------------------- names
    def name(n, ref):
        wb.define_name(n, "=" + ref)

    # _Control
    wc = ws["_Control"]
    control = [
        ("Key", "Value"), ("Schema_Version", SCHEMA_VERSION), ("Generator_Version", VERSION),
        ("Consultant_ID", cons.get("Consultant_ID", "")), ("Consultant_Name", cons.get("Consultant_Name", "")),
        ("Export_Consultant_Name", spec.get("export_consultant_name", "")), ("Workbook_File", spec["workbook_file"]),
        ("Issued_Week_Key", spec.get("issued_week_key") or ""), ("Data_Provenance_Flag", spec.get("provenance_flag") or ""),
        ("Export_Name_Mode", spec.get("export_name_mode", "")), ("Record_Key_Template", method.record_key_template or ""),
        ("Record_Key_Fallback", FALLBACK_KEY_TEMPLATE), ("Key_Template_Verified", "Yes" if method.record_key_template else "No"),
        ("Status_Basis", method.status_basis), ("Blank_RAG_Label", method.blank_rag),
        ("Method_Verified_Against_History", "Yes" if method.verified else "No"),
        ("Rows", len(rows)), ("Projects", len(projects)), ("Evidence_Slots", n_ev_slots), ("KPIs", len(spec["kpi_ref"])),
        ("Calendar_Weeks", len(spec["calendar"])), ("Template", "Yes" if template else "No"),
        ("Test_Fixture", "Yes" if spec.get("test_fixture") else "No"),
    ] + [(f"Source_SHA256:{k}", v or "missing") for k, v in sorted((spec.get("fingerprints") or {}).items())]
    control_rows = {}
    for i, (k, v) in enumerate(control):
        fmt = st.head if i == 0 else st.ref
        wc.write_string(i, 0, k, fmt)
        _write_value(wc, i, 1, v, fmt)
        control_rows[k] = i + 1
    wc.set_column(0, 0, 34)
    wc.set_column(1, 1, 70)
    for n in ("Consultant_ID", "Consultant_Name", "Export_Consultant_Name", "Workbook_File", "Issued_Week_Key", "Data_Provenance_Flag",
              "Key_Template_Verified"):
        name(n, f"_Control!$B${control_rows[n]}")

    # _Lists: calendar + vocabularies
    wl = ws["_Lists"]
    cal = spec["calendar"]
    wl.add_table(0, 0, max(len(cal), 1), len(L.CALENDAR) - 1, {
        "name": L.TABLES["_Lists"], "style": "Table Style Light 1", "autofilter": False,
        "columns": [{"header": c[0], "header_format": st.head} for c in L.CALENDAR]})
    for i, w in enumerate(cal):
        vals = [w["Week_Key"], w.get("Week_Label"), w.get("Week_Start"), w.get("Week_End"), w.get("Submission_Deadline"),
                w.get("Input_Open_DateTime"), w.get("Reporting_Year"), w.get("Week_No")]
        for j, v in enumerate(vals):
            _write_value(wl, i + 1, j, v, st.datetime if isinstance(v, dt.datetime) else st.ref)
    for j, (_, wdt) in enumerate(L.CALENDAR):
        wl.set_column(j, j, wdt)
    last_cal = 1 + max(len(cal), 1)
    name("Calendar_Keys", f"_Lists!$A$2:$A${last_cal}")
    name("Calendar_Labels", f"_Lists!$B$2:$B${last_cal}")
    name("Calendar_Start", f"_Lists!$C$2:$C${last_cal}")
    name("Calendar_End", f"_Lists!$D$2:$D${last_cal}")
    name("Calendar_Deadline", f"_Lists!$E$2:$E${last_cal}")
    lists = spec["lists"]
    for j, (title, key) in enumerate((("Closure_Status", "closure_status"), ("Evidence_Type", "evidence_type"),
                                      ("Evidence_Status", "evidence_status"))):
        col = 10 + j
        wl.write_string(0, col, title, st.head)
        vals = lists[key] or [""]
        for i, v in enumerate(vals):
            wl.write_string(i + 1, col, v, st.ref)
        wl.set_column(col, col, 26)
        cl = xl_col_to_name(col)
        name("List_" + title, f"_Lists!${cl}$2:${cl}${len(vals) + 1}")
    name("KPI_Codes", f"KPI_Reference!$A${L.FIRST_ROW}:$A${lay.r_last}")
    name("Portfolio_Contracts", f"Portfolio!$A${L.FIRST_ROW}:$A${lay.p_last}")
    name("Evidence_IDs", f"Evidence_Register!$A${L.FIRST_ROW}:$A${lay.e_last}")

    # ---------------------------------------------------------------------------------- Overview
    w = ws["Overview"]
    _title(w, st, "PDC HSSE Consultant Reporting Workbook", sub, 8, disclosure, banner_fmt, banner_span=(1, 2))
    w.set_column(0, 0, 2)
    w.set_column(1, 1, 38)
    w.set_column(2, 2, 46)
    w.set_column(3, 3, 16)
    w.set_column(4, 7, 14)
    w.write_string(4, 1, "CONSULTANT", st.section)
    w.write_blank(4, 2, None, st.section)
    ident = [("Consultant full name", cons.get("Consultant_Name") or "Template - assigned by the generator"),
             ("Consultant ID", cons.get("Consultant_ID") or "-"),
             ("Short name", cons.get("Consultant_Short_Name") or "-"),
             ("Consultant company", cons.get("Consultant_Company") or "Not recorded (optional field - no authoritative source)"),
             ("Identity status", cons.get("Identity_Verification_Status") or "-")]
    for i, (lab, val) in enumerate(ident):
        w.write_string(5 + i, 1, lab, st.label)
        w.write_string(5 + i, 2, str(val), st.value)
    w.write_string(11, 1, "REPORTING PERIOD", st.section)
    w.write_blank(11, 2, None, st.section)
    w.write_string(12, 1, "Reporting week (controlled parameter)", st.label)
    wk_val = week.get("Week_Key")
    if template:
        _write_value(w, 12, 2, wk_val, st.value_param_edit)
        w.data_validation(12, 2, 12, 2, {"validate": "list", "source": "=Calendar_Keys",
                                         "input_title": "Reporting week", "input_message": "P&TS: select the reporting week (Week_Key = year x 100 + week)."})
    else:
        _write_value(w, 12, 2, wk_val, st.value_param)
    name("Reporting_Week_Key", "Overview!$C$13")
    w.write_string(13, 1, "Week label", st.label)
    _formula(w, 13, 2, 'IF(Reporting_Week_Key="","",IFERROR(T(INDEX(Calendar_Labels,MATCH(Reporting_Week_Key,Calendar_Keys,0))),"Week not in calendar"))',
             st.value, ov["Week_Label"])
    name("Week_Label", "Overview!$C$14")
    w.write_string(14, 1, "Reporting year", st.label)
    _formula(w, 14, 2, 'IF(Reporting_Week_Key="","",INT(Reporting_Week_Key/100))', st.value_plain, ov["Reporting_Year"])
    name("Reporting_Year", "Overview!$C$15")
    w.write_string(15, 1, "Week number", st.label)
    _formula(w, 15, 2, 'IF(Reporting_Week_Key="","",MOD(Reporting_Week_Key,100))', st.value_plain, ov["Week_No"])
    name("Week_No", "Overview!$C$16")
    w.write_string(16, 1, "Week start", st.label)
    _formula(w, 16, 2, 'IFERROR(IF(INDEX(Calendar_Start,MATCH(Reporting_Week_Key,Calendar_Keys,0))="","",INDEX(Calendar_Start,MATCH(Reporting_Week_Key,Calendar_Keys,0))),"")', st.value_date, ov["Week_Start"] or "")
    w.write_string(17, 1, "Week end", st.label)
    _formula(w, 17, 2, 'IFERROR(IF(INDEX(Calendar_End,MATCH(Reporting_Week_Key,Calendar_Keys,0))="","",INDEX(Calendar_End,MATCH(Reporting_Week_Key,Calendar_Keys,0))),"")', st.value_date, ov["Week_End"] or "")
    w.write_string(18, 1, "Submission cut-off", st.label)
    _formula(w, 18, 2, f'IFERROR(IF(INDEX(Calendar_Deadline,MATCH(Reporting_Week_Key,Calendar_Keys,0))="","{NO_CUTOFF}",'
                       f'INDEX(Calendar_Deadline,MATCH(Reporting_Week_Key,Calendar_Keys,0))),"{NO_CUTOFF}")', st.value_dt, ov["Cutoff"])
    w.write_string(20, 1, "PORTFOLIO AND REPORTING STATUS", st.section)
    w.write_blank(20, 2, None, st.section)
    kr = lay.kr
    stats = [
        ("Assigned projects (frozen project master)", f'COUNTA({lay.pr("Contract_No")})', st.value_int, ov["Assigned"]),
        ("KPI rows in this workbook", f'COUNTA({kr("Row_ID")})', st.value_int, ov["KPI_Rows"]),
        ("KPI values entered (all rows)", f'COUNTIF({kr("Input_Status")},"Entered")', st.value_int, ov["Entered"]),
        ("KPI value completion (entered / rows)", 'IF(C23=0,"",C24/C23)', st.value_pct, ov["Value_Completion"]),
        ("Required inputs (routing in force)", f'COUNTIF({kr("Input_Route")},"Consultant-entered")', st.value_int, ov["Required"]),
        ("Completed required inputs", f'COUNTIFS({kr("Input_Route")},"Consultant-entered",{kr("Input_Status")},"Entered")', st.value_int, ov["Completed"]),
        ("Reporting completion (required inputs)", 'IF(C26=0,"Not available - input routing pending P&TS approval",C27/C26)', st.value_pct, ov["Reporting_Completion"]),
        ("Evidence required", f'COUNTIF({kr("Evidence_Required")},"Y")', st.value_int, ov["Ev_Required"]),
        ("Evidence referenced (required rows)", f'COUNTIFS({kr("Evidence_Required")},"Y",{kr("Evidence_Status")},"Referenced")', st.value_int, ov["Ev_Referenced"]),
        ("Evidence coverage", f'IF(C29=0,IF(COUNTIF({kr("Evidence_Required")},"Pending")>0,"Not available - evidence requirement pending","No evidence required"),C30/C29)',
         st.value_pct, ov["Ev_Coverage"]),
        ("Evidence verification", None, st.value, "Not verified - verification is performed by P&TS after submission"),
        ("Validation checks failing", f'COUNTIF(Validation!$E${L.FIRST_ROW}:$E${L.FIRST_ROW + len(VALIDATION_CHECKS) - 1},"FAIL")', st.value_int, ov["Failing"]),
        ("Submission readiness", 'IF(C33>0,"Draft / Incomplete - resolve the failing validation checks",IF(C26=0,"Not assessable - input routing pending P&TS approval","Ready for submission"))',
         st.value, ov["Readiness"]),
    ]
    for i, (lab, f_, fmt, val) in enumerate(stats):
        r = 21 + i
        w.write_string(r, 1, lab, st.label)
        if f_ is None:
            w.write_string(r, 2, val, fmt)
        else:
            _formula(w, r, 2, f_, fmt, val)
    w.conditional_format(33, 2, 33, 2, {"type": "text", "criteria": "begins with", "value": "Ready", "format": st.cf_green})
    w.conditional_format(33, 2, 33, 2, {"type": "text", "criteria": "begins with", "value": "Draft", "format": st.cf_amber})
    w.conditional_format(33, 2, 33, 2, {"type": "text", "criteria": "begins with", "value": "Not", "format": st.cf_grey})
    w.write_string(35, 1, "EXECUTIVE SUMMARY", st.section)
    w.write_blank(35, 2, None, st.section)
    w.merge_range(36, 1, 36, 2, "", st.body)
    _formula(w, 36, 1, '"This workbook covers "&C22&" assigned project(s) and "&C23&" KPI row(s) for "&Week_Label&". "&C24&'
                       '" KPI value(s) are entered; "&C33&" validation check(s) fail. Status: "&C34&"."', st.body, ov["Summary"])
    w.set_row(36, 48)
    statements = [
        "Scope: performance of the projects assigned to this consultant, and the consultant's reporting duties for the week. "
        "This workbook contains no personal consultant performance score.",
        "Formal consultant accountability assessment: Governance Pending (no approved framework or weights).",
        "Submission timeliness: a submission is classified as late only against an approved cut-off; without one the status is '"
        + NO_CUTOFF + "'.",
        "Evidence: references registered here are consultant declarations. They are not verified evidence until P&TS reviews them.",
        "Names, IDs and assignments come from the governed entity master (V2.4.1); project names are illustrative, not verified contracts.",
    ]
    for i, s in enumerate(statements):
        w.merge_range(37 + i, 1, 37 + i, 2, s, st.note)
        w.set_row(37 + i, 30)
    w.print_area(0, 0, 37 + len(statements), 3)
    _print(w, st, spec, None, landscape=False)
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True})
    w.set_tab_color(NAVY)
    w.activate()

    # ---------------------------------------------------------------------------------- Portfolio
    w = ws["Portfolio"]
    _title(w, st, "Assigned project portfolio", sub + " · source: frozen project master + governed entity master", 12)
    _legend(w, st, 2, 0)
    _table(w, L.TABLES["Portfolio"], L.PORTFOLIO, L.FIRST_ROW, len(projects), st)
    pf = lay.portfolio_formulas()
    for i, p in enumerate(projects):
        r = L.FIRST_ROW - 1 + i
        for j, (cname, kind, _w) in enumerate(L.PORTFOLIO):
            fmt = _cell_fmt(st, kind, cname)
            if cname in pf:
                _formula(w, r, j, pf[cname].format(r=r + 1), fmt, calc["projects"][i][cname])
            else:
                _write_value(w, r, j, p.get(cname), fmt)
    pr0, pr1 = L.FIRST_ROW - 1, L.FIRST_ROW - 1 + max(len(projects), 1) - 1
    vcol = L.P["Validation_Status"]
    w.conditional_format(f"{vcol}{pr0 + 1}:{vcol}{pr1 + 1}", {"type": "cell", "criteria": "==", "value": '"Ready"', "format": st.cf_green})
    w.conditional_format(f"{vcol}{pr0 + 1}:{vcol}{pr1 + 1}", {"type": "cell", "criteria": "==", "value": '"Draft / Incomplete"', "format": st.cf_amber})
    w.conditional_format(f"{vcol}{pr0 + 1}:{vcol}{pr1 + 1}", {"type": "cell", "criteria": "==", "value": '"Routing pending"', "format": st.cf_grey})
    w.freeze_panes(L.FIRST_ROW - 1, 2)
    _print(w, st, spec, L.FIRST_ROW - 2, paper=8, pages_wide=1, repeat_cols=(0, 1))
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True, "autofilter": True})
    w.set_tab_color(GREEN)

    # ---------------------------------------------------------------------------------- KPI_Input
    w = ws["KPI_Input"]
    _title(w, st, "Project KPI input", sub + " · enter values in the yellow cells only; blanks stay blank (never zero)", 14)
    _legend(w, st, 2, 0)
    _table(w, L.TABLES["KPI_Input"], L.KPI_INPUT, L.FIRST_ROW, len(rows), st)
    kf = lay.kpi_input_formulas(method)
    audit_vals = ("Loaded_KPI_Value", "Loaded_Target", "Loaded_Achievement_Pct", "Loaded_Status_Key", "Loaded_RAG_Status",
                  "Loaded_Record_Key", "Loaded_Source_File", "Loaded_Week_Label")
    loaded_map = {"Loaded_KPI_Value": "KPI_Value", "Loaded_Target": "Target", "Loaded_Achievement_Pct": "Achievement_Pct",
                  "Loaded_Status_Key": "Status_Key", "Loaded_RAG_Status": "RAG_Status", "Loaded_Record_Key": "Record_Key",
                  "Loaded_Source_File": "Source_File", "Loaded_Week_Label": "Week_Label"}
    for i, rw in enumerate(rows):
        r = L.FIRST_ROW - 1 + i
        ld = rw.get("loaded") or {}
        for j, (cname, kind, _w) in enumerate(L.KPI_INPUT):
            fmt = _cell_fmt(st, kind, cname)
            if cname in kf:
                _formula(w, r, j, kf[cname].format(r=r + 1), fmt, calc["rows"][i][cname])
            elif cname == "Loaded_From_Source":
                w.write_string(r, j, calc["rows"][i]["Loaded_From_Source"], fmt)
            elif cname in audit_vals:
                _write_value(w, r, j, ld.get(loaded_map[cname]), fmt)
            else:
                _write_value(w, r, j, rw.get(cname), fmt)
    k0, k1 = L.FIRST_ROW - 1, L.FIRST_ROW - 1 + max(len(rows), 1) - 1
    col = lambda n: L.K[n]  # noqa: E731
    if rows:
        w.data_validation(k0, 5, k1, 5, {"validate": "decimal", "criteria": "between", "minimum": -1e15, "maximum": 1e15,
                                         "ignore_blank": True, "input_title": "Actual value",
                                         "input_message": "Numbers only. Leave blank if not available - a blank is never treated as zero.",
                                         "error_title": "Numbers only", "error_message": "Enter a number, or leave the cell blank."})
        ci = list(L.K).index
        w.data_validation(k0, ci("Evidence_Reference"), k1, ci("Evidence_Reference"), {
            "validate": "list", "source": "=Evidence_IDs", "ignore_blank": True, "input_title": "Evidence reference",
            "input_message": "Select an Evidence_ID registered in Evidence_Register.", "error_title": "Unknown evidence ID",
            "error_message": "Register the evidence in Evidence_Register first, then select its ID here."})
        w.data_validation(k0, ci("Due_Date"), k1, ci("Due_Date"), {"validate": "date", "criteria": "between",
                                                                     "minimum": dt.date(2000, 1, 1), "maximum": dt.date(2100, 12, 31),
                                                                     "input_title": "Due date", "input_message": "Enter a date (yyyy-mm-dd).",
                                                                     "error_message": "Enter a valid date."})
        w.data_validation(k0, ci("Closure_Status"), k1, ci("Closure_Status"), {"validate": "list", "source": "=List_Closure_Status",
                                                                                 "ignore_blank": True})
        rng = lambda n: f"{col(n)}{k0 + 1}:{col(n)}{k1 + 1}"  # noqa: E731
        w.conditional_format(rng("RAG_Status"), {"type": "cell", "criteria": "==", "value": '"On Target"', "format": st.cf_green})
        w.conditional_format(rng("RAG_Status"), {"type": "cell", "criteria": "==", "value": '"At Risk"', "format": st.cf_amber})
        w.conditional_format(rng("RAG_Status"), {"type": "cell", "criteria": "==", "value": '"Critical"', "format": st.cf_red})
        w.conditional_format(rng("Input_Status"), {"type": "cell", "criteria": "==", "value": '"Missing - required"', "format": st.cf_grey})
        w.conditional_format(rng("Input_Status"), {"type": "cell", "criteria": "==", "value": '"Invalid value"', "format": st.cf_amber})
        w.conditional_format(rng("Input_Status"), {"type": "cell", "criteria": "==", "value": '"Entered"', "format": st.cf_ok})
        w.conditional_format(rng("Evidence_Status"), {"type": "cell", "criteria": "==", "value": '"Required - missing"', "format": st.cf_grey})
        w.conditional_format(rng("Row_Validation"), {"type": "cell", "criteria": "!=", "value": '"OK"', "format": st.cf_issue})
    last_vis = list(L.K).index("Reporting_Week")
    w.freeze_panes(L.FIRST_ROW - 1, 5)
    _print(w, st, spec, L.FIRST_ROW - 2, paper=8, pages_wide=2, repeat_cols=(0, 4))
    w.print_area(0, 0, k1, last_vis)
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True, "autofilter": True})
    w.set_tab_color(AMBER)

    # ---------------------------------------------------------------------------------- Evidence_Register
    w = ws["Evidence_Register"]
    _title(w, st, "Evidence register", sub + " · references only - no documents are stored; verification is done by P&TS", 12)
    _legend(w, st, 2, 0)
    _table(w, L.TABLES["Evidence_Register"], L.EVIDENCE, L.FIRST_ROW, n_ev_slots, st)
    ef = lay.evidence_formulas()
    for i, e in enumerate(evidence_full):
        r = L.FIRST_ROW - 1 + i
        for j, (cname, kind, _w) in enumerate(L.EVIDENCE):
            fmt = _cell_fmt(st, kind, cname)
            if cname in ef:
                _formula(w, r, j, ef[cname].format(r=r + 1), fmt, calc_ev[i][cname])
            else:
                _write_value(w, r, j, e.get(cname), fmt)
    e0, e1 = L.FIRST_ROW - 1, L.FIRST_ROW - 1 + n_ev_slots - 1
    ce = list(L.E).index
    if n_ev_slots:
        w.data_validation(e0, ce("Contract_No"), e1, ce("Contract_No"), {"validate": "list", "source": "=Portfolio_Contracts", "ignore_blank": True})
        w.data_validation(e0, ce("KPI_Code"), e1, ce("KPI_Code"), {"validate": "list", "source": "=KPI_Codes", "ignore_blank": True})
        w.data_validation(e0, ce("Evidence_Type"), e1, ce("Evidence_Type"), {"validate": "list", "source": "=List_Evidence_Type", "ignore_blank": True})
        w.data_validation(e0, ce("Evidence_Status"), e1, ce("Evidence_Status"), {"validate": "list", "source": "=List_Evidence_Status", "ignore_blank": True})
        w.data_validation(e0, ce("Evidence_Date"), e1, ce("Evidence_Date"), {"validate": "date", "criteria": "between",
                                                                           "minimum": dt.date(2000, 1, 1), "maximum": dt.date(2100, 12, 31)})
        cE = L.E["Entry_Check"]
        w.conditional_format(f"{cE}{e0 + 1}:{cE}{e1 + 1}", {"type": "formula", "criteria": f'=AND(${cE}{e0 + 1}<>"",${cE}{e0 + 1}<>"OK")', "format": st.cf_issue})
        cR = L.E["Record_Type"]
        w.conditional_format(f"{cR}{e0 + 1}:{cR}{e1 + 1}", {"type": "text", "criteria": "begins with", "value": "SYNTHETIC", "format": st.cf_red})
    w.freeze_panes(L.FIRST_ROW - 1, 1)
    _print(w, st, spec, L.FIRST_ROW - 2)
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True, "autofilter": True})
    w.set_tab_color(GREEN)

    # ---------------------------------------------------------------------------------- Validation
    w = ws["Validation"]
    _title(w, st, "Submission validation", sub + " · every FAIL must be resolved before submission; INFO and PENDING do not block the consultant", 6)
    _table(w, L.TABLES["Validation"], L.VALIDATION, L.FIRST_ROW, len(VALIDATION_CHECKS), st)
    xr = lay.xr
    vformulas = {
        "V01": f'COUNTIF({kr("Input_Status")},"Missing - required")',
        "V02": f'COUNTIF({kr("Input_Status")},"Invalid value")+SUMPRODUCT(({kr("Due_Date")}<>"")*(NOT(ISNUMBER({kr("Due_Date")}))))',
        "V03": f'SUMPRODUCT(--({kr("Dup_Count")}>1))',
        "V04": f'COUNTIF({kr("KPI_Known")},FALSE)',
        "V05": f'COUNTIF({kr("Contract_Known")},FALSE)',
        "V06": f'SUMPRODUCT(({lay.pr("Consultant_ID")}<>"")*({lay.pr("Consultant_ID")}<>Consultant_ID))',
        "V07": 'IF(COUNTIF(Calendar_Keys,Reporting_Week_Key)=0,1,0)+IF(AND(Issued_Week_Key<>"",Reporting_Week_Key<>Issued_Week_Key),1,0)',
        "V08": f'COUNTIF({kr("Evidence_Status")},"Required - missing")',
        "V09": f'COUNTIFS({kr("Applicability")},"Not applicable*",{kr("Input_Status")},"Entered")',
        "V10": (f'SUMPRODUCT(--ISERROR(KPI_Input!$A${L.FIRST_ROW}:${L.K["Contract_Known"]}${lay.k_last}))'
                f'+SUMPRODUCT(--ISERROR(Data_Export!$A${L.EXPORT_FIRST_ROW}:${lay.X[lay.export_columns[-1]]}${lay.x_last}))'
                f'+SUMPRODUCT(--ISERROR(Portfolio!$A${L.FIRST_ROW}:${L.P["Export_Contractor_Name"]}${lay.p_last}))'),
        "V11": (f'SUMPRODUCT(({kr("Row_ID")}<>"")*(({xr("Record_Key")}="")+({xr("Consultant_ID")}="")+({xr("Contract_No")}="")'
                f'+({xr("KPI_Code")}="")))'),
        "V12": f'SUMPRODUCT(--(COUNTIF({xr("Record_Key")},{xr("Record_Key")})>1))',
        "V13": f'COUNTIFS({lay.er("Entry_Check")},"<>OK",{lay.er("Evidence_ID")},"<>")',
        "V14": f'COUNTIF({kr("Evidence_Status")},"Reference not in register")',
        "V15": f'COUNTIFS({kr("Value_Changed")},TRUE,{kr("Loaded_From_Source")},"Y")',
        "V16": f'COUNTIF({kr("Input_Route")},"{PENDING_ROUTE_LABEL}")',
        "V17": 'IF(Key_Template_Verified="Yes",0,1)',
    }
    for i, (cid_, check, scope, typ, guide) in enumerate(VALIDATION_CHECKS):
        r = L.FIRST_ROW - 1 + i
        w.write_string(r, 0, cid_, st.key)
        w.write_string(r, 1, check, st.ref_wrap)
        w.write_string(r, 2, scope, st.ref)
        _formula(w, r, 3, vformulas[cid_], st.calc_int, calc["validation"][i]["Result_Count"])
        if typ == "FAIL":
            sf = f'IF(D{r + 1}=0,"PASS","FAIL")'
        elif typ == "INFO":
            sf = f'IF(D{r + 1}=0,"PASS","INFO")'
        else:
            sf = f'IF(D{r + 1}=0,"PASS","PENDING")'
        _formula(w, r, 4, sf, st.calc, calc["validation"][i]["Status"])
        w.write_string(r, 5, guide, st.ref_wrap)
        w.set_row(r, 32)
    v0, v1 = L.FIRST_ROW, L.FIRST_ROW + len(VALIDATION_CHECKS) - 1
    w.conditional_format(f"E{v0}:E{v1}", {"type": "cell", "criteria": "==", "value": '"PASS"', "format": st.cf_green})
    w.conditional_format(f"E{v0}:E{v1}", {"type": "cell", "criteria": "==", "value": '"FAIL"', "format": st.cf_amber})
    w.conditional_format(f"E{v0}:E{v1}", {"type": "cell", "criteria": "==", "value": '"INFO"', "format": st.cf_grey})
    w.conditional_format(f"E{v0}:E{v1}", {"type": "cell", "criteria": "==", "value": '"PENDING"', "format": st.cf_grey})
    w.freeze_panes(L.FIRST_ROW - 1, 0)
    _print(w, st, spec, L.FIRST_ROW - 2)
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True})
    w.set_tab_color(PROV)

    # ---------------------------------------------------------------------------------- Data_Export (machine-readable)
    w = ws["Data_Export"]
    cols = spec["export_columns"]
    w.add_table(0, 0, max(len(rows), 1), len(cols) - 1, {
        "name": L.TABLES["Data_Export"], "style": "Table Style Light 1", "banded_rows": False, "autofilter": True,
        "columns": [{"header": c, "header_format": st.machine_head} for c in cols]})
    xf = lay.export_formulas(method, FALLBACK_KEY_TEMPLATE)
    for i in range(len(rows)):
        r = L.EXPORT_FIRST_ROW - 1 + i
        for j, c in enumerate(cols):
            _formula(w, r, j, xf[c].format(k=r + 1 + (L.FIRST_ROW - L.EXPORT_FIRST_ROW)), st.machine, calc["export"][i][c])
    for j, c in enumerate(cols):
        w.set_column(j, j, 14 if c not in ("Record_Key", "Project_Name", "KPI_Name", "Source_File", "Contractor_Name") else 30)
    w.freeze_panes(1, 0)
    _print(w, st, spec, 0, paper=8, pages_wide=2, repeat_cols=(0, 3))
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True, "autofilter": True})
    w.set_tab_color(MUTED)

    # ---------------------------------------------------------------------------------- KPI_Reference
    w = ws["KPI_Reference"]
    _title(w, st, "KPI reference", "Copied from '01 KPI Master' and the KPI direction change log. Unit = 'Proposed_Unit_Review' "
           "(proposed, under review). Input routes are approved only where Route_Source says so.", 12)
    _table(w, L.TABLES["KPI_Reference"], L.KPI_REF, L.FIRST_ROW, len(spec["kpi_ref"]), st)
    for i, k in enumerate(spec["kpi_ref"]):
        r = L.FIRST_ROW - 1 + i
        for j, (cname, kind, _w) in enumerate(L.KPI_REF):
            _write_value(w, r, j, k.get(cname), _cell_fmt(st, kind, cname))
    w.freeze_panes(L.FIRST_ROW - 1, 1)
    _print(w, st, spec, L.FIRST_ROW - 2, paper=8, pages_wide=2, repeat_cols=(0, 2))
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True, "format_columns": True, "autofilter": True})
    w.set_tab_color(MUTED)

    # ---------------------------------------------------------------------------------- Instructions
    w = ws["Instructions"]
    _title(w, st, "Instructions / التعليمات", sub, 4)
    w.set_column(0, 0, 30)
    w.set_column(1, 1, 70)
    w.set_column(2, 2, 2)
    w.set_column(3, 3, 70)
    w.write_string(3, 0, "Topic", st.head)
    w.write_string(3, 1, "English", st.head)
    w.write_string(3, 3, "العربية", st.head_ar)
    for i, (topic, en, ar) in enumerate(INSTRUCTIONS):
        r = 4 + i
        w.write_string(r, 0, topic, st.value)
        w.write_string(r, 1, en, st.body)
        w.write_string(r, 3, ar, st.body_ar)
        w.set_row(r, 78)
    _print(w, st, spec, 3)
    w.protect("", {"select_locked_cells": True, "select_unlocked_cells": True})
    w.set_tab_color(NAVY)

    for h in L.HIDDEN_SHEETS:
        ws[h].protect("", {"select_locked_cells": True, "select_unlocked_cells": True})
        ws[h].hide()
    wb.close()
    return calc, lay


INSTRUCTIONS = [
    ("1. Reporting week",
     "The reporting week is ONE controlled parameter: Overview > 'Reporting week'. P&TS sets it when the workbook is issued and every sheet "
     "uses it - the week is never typed anywhere else. For a new week, P&TS issues a new workbook with the same layout from the generator.",
     "أسبوع التقرير معامل واحد مضبوط في ورقة Overview (Reporting week). تحدده P&TS عند إصدار المصنف وتعتمد عليه جميع الأوراق، ولا يُكتب الأسبوع في أي موضع آخر. لكل أسبوع جديد تُصدر P&TS مصنفاً جديداً بالتصميم نفسه من المولّد."),
    ("2. Entering KPI values",
     "Open KPI_Input. Enter the actual value of each KPI for each project in the yellow 'Actual_Value' column (numbers only). Leave the cell "
     "blank if the value is not available - a blank stays blank and is never treated as zero. Targets, directions, units and definitions come "
     "from the KPI master and are locked.",
     "افتح ورقة KPI_Input وأدخل القيمة الفعلية لكل مؤشر ولكل مشروع في العمود الأصفر Actual_Value (أرقام فقط). اترك الخلية فارغة إذا لم تتوفر القيمة؛ فالخلية الفارغة تبقى فارغة ولا تُعامَل صفراً. المستهدفات والاتجاهات والوحدات والتعاريف مأخوذة من سجل المؤشرات الرئيسي ومقفلة."),
    ("3. Identifying missing inputs",
     "Input_Status shows 'Missing - required' for every consultant-entered KPI without a value (see also Validation > V01). "
     "'Not entered (route pending)' means P&TS has not yet approved whether the KPI is a consultant input - it is not counted as missing.",
     "يعرض عمود Input_Status عبارة Missing - required لكل مؤشر يُدخِله الاستشاري دون قيمة (وراجع الفحص V01 في ورقة Validation). أما عبارة Not entered (route pending) فتعني أن P&TS لم تعتمد بعد مسار إدخال المؤشر، ولا يُحتسب ناقصاً."),
    ("4. Registering evidence",
     "Add one row per evidence item in Evidence_Register (ID, contract, KPI, type, reference, date, status), then select the Evidence_ID in "
     "KPI_Input > Evidence_Reference. Do not attach files - reference the document number or location. The workbook never marks evidence "
     "as verified; P&TS verifies it after submission.",
     "أضف صفاً لكل دليل في ورقة Evidence_Register (المعرّف، العقد، المؤشر، النوع، المرجع، التاريخ، الحالة)، ثم اختر معرّف الدليل في عمود Evidence_Reference بورقة KPI_Input. لا ترفق ملفات؛ اكتب رقم المستند أو موقعه. لا يضع المصنف أي دليل في حالة «متحقق منه»؛ تتحقق P&TS من الأدلة بعد التسليم."),
    ("5. Resolving validation issues",
     "Validation lists every check with a count and a status. Row-level messages appear in KPI_Input > Row_Validation and Evidence_Register > "
     "Entry_Check. Resolve every FAIL before submission; INFO and PENDING lines do not block the consultant.",
     "تعرض ورقة Validation كل فحص مع العدد والحالة، وتظهر رسائل كل صف في عمود Row_Validation بورقة KPI_Input وعمود Entry_Check بورقة Evidence_Register. عالج جميع حالات FAIL قبل التسليم، أما INFO وPENDING فلا تمنع التسليم."),
    ("6. Preparing the weekly submission",
     "When Overview > 'Submission readiness' shows 'Ready for submission', save the workbook in Excel without renaming it and send it to P&TS. "
     "Do not save it in another format: P&TS consolidates the Data_Export sheet with the reporting package tools.",
     "عندما تظهر جاهزية التسليم (Submission readiness) في ورقة Overview بعبارة Ready for submission، احفظ المصنف في Excel دون تغيير اسمه وأرسله إلى P&TS. لا تحفظه بصيغة أخرى؛ تجمّع P&TS ورقة Data_Export بأدوات حزمة التقارير."),
    ("7. Editable cells",
     "Only cells with the yellow input fill are editable: KPI_Input > Actual_Value, Evidence_Reference, Deficiency, Corrective_Action, "
     "Action_Owner, Due_Date, Closure_Status, Remarks; and the input columns of Evidence_Register.",
     "الخلايا ذات التعبئة الصفراء فقط قابلة للتعديل: في ورقة KPI_Input أعمدة Actual_Value وEvidence_Reference وDeficiency وCorrective_Action وAction_Owner وDue_Date وClosure_Status وRemarks، وأعمدة الإدخال في ورقة Evidence_Register."),
    ("8. Cells that must not be modified",
     "Grey (calculated) and white (reference) cells, the Data_Export and KPI_Reference sheets and the hidden _Lists / _Control sheets. "
     "Do not insert, delete, sort or move rows: the export depends on the row order. Sheets are protected WITHOUT a password, to prevent "
     "accidental edits only.",
     "الخلايا الرمادية (المحسوبة) والبيضاء (المرجعية)، وورقتا Data_Export وKPI_Reference، والأوراق المخفية. لا تُدرج صفوفاً ولا تحذفها ولا ترتبها ولا تنقلها؛ فالتصدير يعتمد على ترتيب الصفوف. الأوراق محمية دون كلمة مرور لمنع التعديل غير المقصود فقط."),
]
