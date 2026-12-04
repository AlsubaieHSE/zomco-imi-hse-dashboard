"""Readers for the recovered sources.

* read_workbook: one consultant workbook (layout 'PDC KPI - Consultant Weekly Input', V2). Values are read from the
  project input sheets (the cells the consultant typed), routes from the KPI master sheet the rows point to, and the
  Data_Export sheet's cached values are read separately so the two can be compared.
* read_datajson: the HTML prototype dataset; values are uint16, project-major ((p*K)+k)*W + w, nullCode = blank,
  value = raw / scale[k].
"""
import array
import base64
import json
import os
import re

import openpyxl

PROJECT_FIRST_ROW, KPI_COUNT = 12, 123
MASTER_FIRST_ROW = 4
INPUT_COLS = {"KPI_Name": 1, "Description": 2, "Domain": 3, "Unit": 4, "Target": 5, "Performance_Direction": 6,
              "Actual_Value": 7, "Evidence_Reference": 8, "Remarks": 9, "Deficiency": 10, "Corrective_Action": 11,
              "Action_Owner": 12, "Due_Date": 13}
MASTER_COLS = ["KPI_Code", "Source_ID", "KPI_Name", "Description", "Domain", "Department", "Frequency", "Unit",
               "Performance_Direction", "Target", "Evidence_Requirement", "Mandatory_Role", "Mandatory_Standard_KPI",
               "V2_Input_Route", "V2_Entry_Rule"]
EXPORT_COLS = ["Consultant_ID", "Consultant_Name", "Contract_No", "Project_Name", "Contractor_Name", "Operating_Area",
               "Department", "Performance_Profile", "Project_Status", "Reporting_Year", "Week_No", "Week_Label", "KPI_Code",
               "KPI_Name", "KPI_Value", "Target", "Performance_Direction", "Evidence_Reference", "Remarks", "Deficiency",
               "Corrective_Action", "Action_Owner", "Due_Date", "Submission_Status", "Mandatory_Role",
               "Mandatory_Standard_KPI", "V2_Input_Route", "V2_Entry_Rule"]
CONSULTANT_ROUTES = ("Current Consultant Input", "Mixed")
ERROR_RE = re.compile(r"^#(REF!|VALUE!|DIV/0!|N/A|NAME\?|NUM!|NULL!)")


def _blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def read_workbook(path):
    f = openpyxl.load_workbook(path)                     # formulas
    v = openpyxl.load_workbook(path, data_only=True)    # cached values (as last saved)
    out = {"file": os.path.basename(path), "sheets": f.sheetnames, "issues": []}
    ps = v["Portfolio Summary"]
    out["consultant"] = {"Consultant_ID": ps["B3"].value, "Consultant_Name": ps["B4"].value, "Reporting_Year": ps["B5"].value,
                         "Week_No": ps["B6"].value, "Week_Label": ps["B7"].value, "Consultant_Company_Source": ps["B8"].value}
    km = f["KPI Master (Technical)"]
    master = []
    for r in range(MASTER_FIRST_ROW, MASTER_FIRST_ROW + KPI_COUNT):
        master.append({c: km.cell(r, i + 1).value for i, c in enumerate(MASTER_COLS)})
    out["kpi_master"] = master
    # formula census + cached errors
    n_formula, errors = 0, []
    for ws in f.worksheets:
        wsv = v[ws.title]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    n_formula += 1
                    cv = wsv[c.coordinate].value
                    if isinstance(cv, str) and ERROR_RE.match(cv):
                        errors.append(f"{ws.title}!{c.coordinate}={cv}")
    out["formula_cells"], out["formula_errors"] = n_formula, errors
    # project sheets
    projects, inputs = [], []
    for name in f.sheetnames:
        if not re.fullmatch(r"\d{10}", name):
            continue
        ws = f[name]
        hdr = {"Contract_No": str(ws["B4"].value), "Operation_Area": ws["D4"].value, "Department_Display": ws["F4"].value,
               "Consultant_Name": ws["H4"].value, "Project_Name": ws["B5"].value, "Contractor_Name_Source": ws["D5"].value,
               "Consultant_ID": ws["F5"].value, "Reporting_Week": ws["H5"].value, "Operation_Area_Name": ws["B6"].value,
               "Site_Location": ws["D6"].value, "Consultant_Company_Source": ws["H6"].value, "Sheet": name}
        if hdr["Contract_No"] != name:
            out["issues"].append(f"sheet {name}: B4 contract {hdr['Contract_No']}")
        projects.append(hdr)
        for k in range(KPI_COUNT):
            r = PROJECT_FIRST_ROW + k
            rec = {c: ws.cell(r, i).value for c, i in INPUT_COLS.items()}
            m = master[k]
            ref = ws.cell(r, 17).value  # Q = ='KPI Master (Technical)'!N<row>
            exp_ref = f"='KPI Master (Technical)'!N{MASTER_FIRST_ROW + k}"
            if ref != exp_ref:
                out["issues"].append(f"{name}!Q{r}: route formula {ref!r} (expected {exp_ref})")
            if rec["KPI_Name"] != m["KPI_Name"]:
                out["issues"].append(f"{name}!A{r}: KPI name {rec['KPI_Name']!r} differs from master row {m['KPI_Name']!r}")
            rec.update({"Contract_No": name, "Consultant_ID": hdr["Consultant_ID"], "KPI_Code": m["KPI_Code"],
                        "Route": m["V2_Input_Route"], "Mandatory_Role": m["Mandatory_Role"], "Row": r})
            inputs.append(rec)
    out["projects"], out["inputs"] = projects, inputs
    # Data_Export: header row 3, data from row 4 (cached values)
    de, dv = f["Data_Export"], v["Data_Export"]
    hdr = [de.cell(3, c).value for c in range(1, 29)]
    if hdr != EXPORT_COLS:
        out["issues"].append(f"Data_Export header differs: {hdr}")
    rows = []
    for r in range(4, de.max_row + 1):
        if _blank(dv.cell(r, 1).value) and _blank(de.cell(r, 1).value):
            continue
        rows.append({c: dv.cell(r, i + 1).value for i, c in enumerate(EXPORT_COLS)} | {"_row": r})
    out["data_export"] = rows
    # Portfolio summary (cached)
    summ = []
    for r in range(11, 11 + len(projects)):
        summ.append({"Contract_No": str(ps.cell(r, 1).value), "Entered": ps.cell(r, 6).value, "Required": ps.cell(r, 7).value,
                     "Completion": ps.cell(r, 8).value, "Evidence": ps.cell(r, 9).value, "Readiness": ps.cell(r, 10).value,
                     "Total": ps.cell(r, 11).value, "NonConsultant": ps.cell(r, 12).value})
    out["portfolio_summary"] = summ
    return out


def recompute_project_status(wbrec):
    """Re-compute the Portfolio Summary from the raw input cells with the workbook's own formula logic."""
    res = {}
    for p in wbrec["projects"]:
        rows = [i for i in wbrec["inputs"] if i["Contract_No"] == p["Contract_No"]]
        req = [i for i in rows if i["Route"] in CONSULTANT_ROUTES]
        ent = [i for i in req if not _blank(i["Actual_Value"])]
        evd = [i for i in req if not _blank(i["Evidence_Reference"])]
        res[p["Contract_No"]] = {"Entered": len(ent), "Required": len(req), "Evidence": len(evd),
                                 "Readiness": "No Consultant Inputs" if not req else
                                 ("Ready (Local Validation)" if len(ent) == len(req) else "Draft / Incomplete"),
                                 "Total": len(rows)}
    return res


def read_datajson(path):
    d = json.load(open(path, encoding="utf-8"))
    raw = base64.b64decode(d["values"])
    a = array.array("H")
    a.frombytes(raw)
    P, K, W = len(d["projects"]), len(d["kpis"]), d["meta"]["weeks"]
    if len(a) != P * K * W:
        raise ValueError(f"data.json values: {len(a)} cells, expected {P}x{K}x{W}")
    nul, sc = d["meta"]["nullCode"], d["meta"]["scale"]

    def value(p, k, w):
        x = a[((p * K) + k) * W + w]
        return None if x == nul else x / sc[k]
    d["_value"], d["_dims"] = value, (P, K, W)
    return d
